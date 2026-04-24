import sys
from pathlib import Path
from steamguard import LoginConfirmType, SteamMobile
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import asyncio
from typing import Any, Awaitable, Callable, Dict, Optional

from utils.logger import get_custom_logger
from database.db_utils import get_accounts_without_guard, update_account_guard_enabled

logger = get_custom_logger()


from utils.guard_email_utils import get_2fa_code_steamguard  # noqa: E402

# Progress tracking callback (will be set by API server)
progress_callback: Optional[Callable[[str, int, str, str], Awaitable[None]]] = None


def set_progress_callback(
    callback: Callable[[str, int, str, str], Awaitable[None]]
) -> None:
    """Set the progress callback function for real-time updates"""
    global progress_callback
    progress_callback = callback


async def emit_progress(
    message: str, progress: int, stage: str, level: str = "INFO"
) -> None:
    """Emit progress update if callback is set"""
    if progress_callback:
        await progress_callback(message, progress, stage, level)


async def process_account(
    account: Dict[str, Any], semaphore: asyncio.Semaphore, account_index: int, total_accounts: int
) -> bool:
    """
    Process a single account from database with progress tracking

    Args:
        account: Dictionary containing account data from database
        semaphore: Semaphore for concurrency control
        account_index: Current account index (0-based)
        total_accounts: Total number of accounts

    Returns:
        bool: True if successful, False otherwise
    """
    async with semaphore:
        steam_username: Optional[str] = None
        try:
            steam_username = account.get('username')
            steam_password = account.get('password')
            email_id = account.get('email')
            
            if not all([steam_username, steam_password, email_id]):
                logger.error("Invalid account data: missing required fields")
                await emit_progress(
                    f"Skipped invalid account: {steam_username}", 0, "Processing", "ERROR"
                )
                return False

            assert steam_username is not None
            assert steam_password is not None
            assert email_id is not None

            logger.info(
                f"Processing account {account_index + 1}/{total_accounts}: {steam_username}"
            )
            await emit_progress(
                f"Processing account: {steam_username} ({account_index + 1}/{total_accounts})",
                int((account_index / total_accounts) * 80) + 10,  # 10-90% range
                "Processing",
            )

            # Initialize Steam Mobile authenticator
            mobile: SteamMobile = SteamMobile(steam_username, steam_password)
            from pathlib import Path
            home_dir = Path.home()
            mobile.default_folder = str(home_dir / "AppData" / "Roaming" / "steamguard")

            # Steam authentication process
            logger.info(f"Connecting to Steam for {steam_username}")
            mobile.get_steampowered()
            mobile.get_steamcommunity()

            code_type: LoginConfirmType = mobile.login()

            if code_type == LoginConfirmType.none:
                mobile.confirm_login()
            elif code_type == LoginConfirmType.email:
                mobile_code: str | None = get_2fa_code_steamguard(email_id, is_confirm_code=False)
                if not mobile_code:
                    logger.error(
                        f"Could not get Steam Guard code for {steam_username}"
                    )
                    await emit_progress(
                        f"Failed to get code for {steam_username}",
                        0,
                        "Processing",
                        "ERROR",
                    )
                    return False
                mobile.confirm_login(mobile_code)

            # Add mobile authenticator
            logger.info(f"Adding mobile authenticator for {steam_username}")
            mobile.add_mobile_auth()

            # Export mobile data
            data_mobile = mobile.export_mobile()

            # Get email confirmation code
            # Note: email_id here is the HideMyEmail address, not the password
            # The actual email password retrieval should happen from iCloud account
            logger.info(f"Getting email confirmation code for {steam_username}")
            email_code_confirm: str | None = get_2fa_code_steamguard(email_id, is_confirm_code=True)

            if not email_code_confirm:
                logger.error(
                    f"Could not get email confirmation code for {steam_username}"
                )
                await emit_progress(
                    f"Failed to get email code for {steam_username}",
                    0,
                    "Processing",
                    "ERROR",
                )
                return False

            # Confirm mobile authenticator
            mobile.add_mobile_auth_confirm(email_code_confirm)
            mobile.save_exported_data(data_mobile, f"{mobile.account_name}_mobile.json")

            logger.info(f"Successfully generated mobile auth for {steam_username}")
            await emit_progress(
                f"Completed: {steam_username}", 0, "Processing", "SUCCESS"
            )

            # Update database to mark guard as enabled
            shared_secret = getattr(mobile, 'shared_secret', None)
            identity_secret = getattr(mobile, 'identity_secret', None)
            revocation_code = getattr(mobile, 'revocation_code', None)
            
            update_account_guard_enabled(
                steam_username,
                guard_enabled=1,
                shared_secret=shared_secret,
                identity_secret=identity_secret,
                revocation_code=revocation_code
            )

            return True

        except Exception as e:
            logger.error(
                f"Error processing account {steam_username if steam_username is not None else 'unknown'}: {e}"
            )
            await emit_progress(
                f"Error processing account: {str(e)[:50]}...", 0, "Processing", "ERROR"
            )
            return False


async def apply_steamguard_all() -> Dict[str, Any]:
    """
    Load and process Steam Guard accounts from database with progress tracking

    Returns:
        Dict containing processing results
    """
    try:
        logger.info("Starting Steam Guard linker process for accounts without guard enabled")
        await emit_progress("Initializing Steam Guard linker", 5, "Initializing")

        # Get accounts from database where guard_enabled = 0
        accounts = get_accounts_without_guard()
        
        if not accounts:
            logger.info("No accounts to process - all accounts already have Steam Guard enabled")
            await emit_progress("No accounts found to process", 100, "Complete", "INFO")
            return {
                "status": "success",
                "accounts_processed": 0,
                "message": "No accounts to process - all have Steam Guard enabled",
            }

        total_accounts = len(accounts)
        logger.info(f"Found {total_accounts} accounts to process from database")
        await emit_progress(
            f"Found {total_accounts} accounts to process", 10, "Processing"
        )

        # Create semaphore for concurrency control
        semaphore: asyncio.Semaphore = asyncio.Semaphore(3)

        # Process accounts with progress tracking
        successful_count = 0
        failed_count = 0

        # Create tasks with index tracking
        tasks = []
        for index, account in enumerate(accounts):
            task = process_account(account, semaphore, index, total_accounts)
            tasks.append(task)

        try:
            # Execute all tasks and collect results
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Count successful and failed processes
            for result in results:
                if isinstance(result, Exception):
                    failed_count += 1
                    logger.error(f"Task failed with exception: {result}")
                elif result is True:
                    successful_count += 1
                else:
                    failed_count += 1
        except asyncio.CancelledError:
            logger.warning("Task gathering was cancelled")
            raise

        logger.info(
            f"Account processing completed. Success: {successful_count}, Failed: {failed_count}"
        )

        # Final completion
        completion_message = (
            f"Processing complete! Success: {successful_count}, Failed: {failed_count}"
        )
        logger.info(completion_message)
        await emit_progress(completion_message, 100, "Complete", "SUCCESS")

        return {
            "status": "success",
            "accounts_processed": successful_count,
            "accounts_failed": failed_count,
            "total_accounts": total_accounts,
            "message": completion_message,
        }

    except Exception as e:
        error_message = f"Fatal error in apply_steamguard_all: {str(e)}"
        logger.critical(error_message)
        await emit_progress(error_message, 0, "Error", "ERROR")
        raise


if __name__ == "__main__":
    asyncio.run(apply_steamguard_all())
