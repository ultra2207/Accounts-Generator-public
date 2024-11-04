
from zdatabaseutils import update_secrets, update_steamguard_status
from zguardemailutils import get_steam_authenticator_code
def add_steamguard(email, steamguardporxy):
    # processing using proxy implementation


    identity_secret, shared_secret = "", ""
    update_secrets(email, identity_secret, shared_secret)
    update_steamguard_status(email, True)
    pass
