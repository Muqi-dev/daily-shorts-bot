# Sirf EK baar apne laptop par chalana hai (Kali ya Windows), client_secret.json isi folder mein ho.
from google_auth_oauthlib.flow import InstalledAppFlow
flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", ["https://www.googleapis.com/auth/youtube.upload"])
c = flow.run_local_server(port=8085, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", c.client_id)
print("YT_CLIENT_SECRET =", c.client_secret)
print("YT_REFRESH_TOKEN =", c.refresh_token)
