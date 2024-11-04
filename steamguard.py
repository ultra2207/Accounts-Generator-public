
from zdatabaseutils import update_secrets, update_steamguard_status
def add_steamguard(email, steamguardporxy):
    # processing using proxy implementation


    identity_secret, shared_secret = "", ""
    update_secrets(email, identity_secret, shared_secret)
    update_steamguard_status(email, True)
    pass
