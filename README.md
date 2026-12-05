# Locate

Find a place from a latitude/longitude or a street address. Locate shows it on a zoomable map,
with its position in your chosen format and its street address.

Open it at https://jlblan2.github.io/locate/ on any computer (Windows, Mac, Linux) or phone
(iPhone, Android). To install it like an app:

- **iPhone (Safari):** Share button > Add to Home Screen.
- **Android (Chrome):** menu > Install app (or Add to Home screen).
- **Windows / Mac / Linux (Chrome or Edge):** the install icon at the right end of the address bar.

## Using it

- Type an address (e.g. `1600 Pennsylvania Ave NW, Washington DC`) or a position, and press Find.
  When several places match, pick one from the list.
- A position can be typed in any of the three formats, with N/S/E/W letters or minus signs
  (minus = South or West):
  - `27.50417, -80.3` or `27.50417 N 80.3 W`
  - `27 30.25 N 80 18 W` or `N27 30.250 W080 18.000`
  - `27°30'15"N 80°18'00"W` or `27 30 15 N, 80 18 0 W`
- Open in Google Maps / Open in Google Earth show the same point in Google's apps.
- Tap or click the map to locate any spot; drag the pin to move it. ◎ goes to your own location.
- Settings (⚙) chooses how positions are shown: decimal degrees, degrees and decimal minutes,
  or degrees-minutes-seconds, with fewer/normal/more decimal places.

## Data

Addresses come from OpenStreetMap through Nominatim (main) and Photon (backup); maps are Esri
World Street Map and World Imagery. No keys or accounts. The app shell and the map pictures you
have viewed are kept on the device, so it opens without signal; address lookups need a connection.

`tests.html` checks the reading and writing of positions (63 checks, 1845 round trips).

Copyright (c) 2026 N. Tesla, Inc. All rights reserved. See LICENSE.
