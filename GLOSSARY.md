# Austrian mobile & broadband quality

How fast Austrian mobile (and later fixed) internet is per network operator,
federal state and month, measured by crowdsourced RTR-Netztest speed tests.

## Speed tests

**Speed test**:
One crowdsourced RTR-Netztest run of download, upload and ping from a single device at a single time and place.
_Avoid_: Measurement, sample, record

**5G test**:
A speed test whose connection used 5G mobile technology.

**Fixed-broadband test**:
A speed test over a fixed line (LAN, WLAN, Ethernet).
_Avoid_: Wired test, home test

**Implausible test**:
A speed test RTR flags as unreliable.

**Demo SIM**:
A SIM on code 232-09 ("PWS-Demo"), used by an apparent A1 lab setup rather than by real customers.

**Test burst**:
More than 10 speed tests of one technology from one device group on one UTC day, e.g. from an automated rig, drive test or campaign. Only a burst's first 10 tests count towards results.
_Avoid_: Loop, spam

**Counted test**:
A speed test that counts towards results: not an implausible test, not from a demo SIM, and not beyond a test burst's first 10.
_Avoid_: Valid test, clean test

**Device group**:
All speed tests from one municipality, SIM code, ASN and device model; the closest stand-in for a single device, since the export has no stable device identifier. Can merge several real users of the same model in one place.
_Avoid_: Device

## Providers

**Network operator**:
One of the three companies running a national mobile network in Austria: A1, Magenta, Drei.
_Avoid_: MNO, carrier

**Mobile provider**:
The company that issued the SIM card used in a speed test, including discount brands and virtual operators.
_Avoid_: Carrier, brand, MVNO

**Fixed provider**:
The retail internet provider of a fixed-broadband test.
_Avoid_: ISP

**Host network**:
The network operator whose infrastructure a mobile or fixed provider's customers actually use; a network operator is its own host network.
_Avoid_: Parent network, underlying network

**Carrying network**:
The network operator whose core network carried a speed test's traffic; the network a mobile test is attributed to. Usually equals the antennas used, except during national roaming.
_Avoid_: Serving network, connected network

## Geography and time

**Federal state**:
One of Austria's nine Bundesländer, with Vienna counted as its own state.
_Avoid_: Region, Bundesland, province

**Low-count cell**:
A network operator × federal state × month (or reporting range) cell with fewer than 100 5G tests. It stays in the results but is flagged, because its median is too imprecise to compare.
_Avoid_: Small cell, sparse cell

**Month**:
A calendar month (e.g. 2024-01); the smallest reporting period.

**Reporting range**:
A run of one or more consecutive whole months that a result covers, e.g. a single month, a calendar year or all time. Its medians come from all its 5G tests together, never from combining monthly medians.
_Avoid_: Period, time unit

## Results

**Fastest network**:
The network operator with the highest median 5G download in a federal state over a reporting range.
_Avoid_: Fastest provider, winner, best network

**Undecided state**:
A federal state with no fastest network for a reporting range, because at least one network operator's cell there is a low-count cell, or the highest medians are exactly equal.
_Avoid_: Tie, no data
