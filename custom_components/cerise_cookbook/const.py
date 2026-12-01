"""Constants for the Cerise Cookbook integration."""

from datetime import timedelta

DOMAIN = "cerise_cookbook"

# Cerise's public backend. The anon key is public by design (it is also in the
# Cerise web app): everything is protected by the database's own access rules,
# and this integration only uses its own secret key, created during setup.
SUPABASE_URL = "https://ruvkirdxpseumtwzbadq.supabase.co"
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ1dmtpcmR4cHNldW10d3piYWRxIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTM2NDU3MTMsImV4cCI6MjEwOTIyMTcxM30._zoj8STMxJepn8MmGNu5PvTUXEZHY05nNV7kQqcvo_o"

# Web app: where you approve the connection code (and sign up).
APP_URL = "https://cerise-app--web.expo.app"
CONNECT_URL = f"{APP_URL}/home-assistant"

CONF_TOKEN = "token"

UPDATE_INTERVAL = timedelta(seconds=60)
PAIRING_POLL_SECONDS = 3
PAIRING_TIMEOUT_SECONDS = 15 * 60
