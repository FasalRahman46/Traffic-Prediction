# Security remediation and deployment checklist

This branch is a reviewable patch for the existing Django app, not a production-ready deployment.

## Before merging or running

1. Revoke/rotate the previously committed Google Maps and OpenWeather credentials in their provider consoles. Check billing and usage logs. Restrict replacements to required APIs and appropriate application restrictions. Do not reuse the old credentials.
2. Stop any running deployment and back up its database securely. Existing plaintext passwords should be considered compromised; notify affected users as appropriate and require new unique passwords.
3. Review repository history and forks for exposed credentials. Coordinate history cleanup with collaborators after rotation. This patch does not rewrite history or remove existing copies.
4. The reconstruction now supplies manage.py, traffic/settings.py and the trafficapp package. Run setup_local.py for loopback-only development, then follow README.md. Before public deployment configure HTTPS, secure cookies, a non-public SECRET_KEY, DEBUG=False, allowed hosts and login throttling.
5. Set GOOGLE_MAPS_API_KEY and OPENWEATHER_API_KEY as process environment variables. The reconstructed settings load a local .env file without overriding existing process variables. setup_local.py creates a unique local secret and leaves provider keys empty.
6. With a backup and staging environment, run python manage.py migrate and python manage.py test trafficapp. Migration 0006 deliberately invalidates all legacy passwords, is irreversible, and preserves user IDs and feedback. Old sessions cannot authenticate with the new role/session format.
7. Authorized operators can reset verified users and admins using python manage.py set_traffic_password user USERNAME or python manage.py set_traffic_password admin USERNAME. To provision a new admin: python manage.py set_traffic_password admin USERNAME --create-admin --email ADMIN_EMAIL. Passwords are prompted interactively, never entered on the command line. Verify account ownership before resets. Resolve duplicate account names before deployment.
8. Verify valid and invalid login, password reset, role separation, CSRF, logout, feedback ownership, provider errors, and route mapping on staging. Do not deploy until these checks pass.

## Design changes

- Legacy account tables retained to preserve feedback relationships; passwords use Django hashers and role-separated sessions with password-derived HMAC invalidation. Public admin registration is blocked. A future migration to Django's native user and permission system is recommended.
- Provider keys are read from environment variables; HTTPS, timeouts and generic error messages are used.
- Accident risk output is explicitly unavailable because the original model ignored live inputs and the trained model is absent. Traffic/weather and route functions remain available with valid credentials.
- Map HTML is generated per request instead of overwriting a shared template.
- Added security regression tests. The reconstructed project includes additional application smoke tests; run them using manage.py as described in README.md. No claim of runtime verification is made.
