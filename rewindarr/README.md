# Rewindarr

[Rewindarr](https://github.com/RaunoT/rewindarr) shows Plex or Jellyfin viewing statistics using Tautulli or Tracearr. It runs the official stable container and keeps its settings, login secret and cached history in Home Assistant app configuration storage.

Open the app at port 8383 and finish the setup before exposing it to other users: initial settings are accessible before setup is complete. Plex requires Tautulli or Tracearr; Jellyfin requires Tracearr. Use an address reachable from the app container for each service. For Plex sign-in, users authenticate with their own Plex account.

The daily workflow checks official stable releases and verifies that the matching public container supports both advertised architectures before publishing a Home Assistant update. Home Assistant installs updates according to the app's own update settings.
