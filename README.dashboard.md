# Rainfall Dashboard

A farm-level dashboard that aggregates every **Analog Rain Gauge** device it has
been granted access to into a single view:

- **Stat tiles** — farm average, wettest gauge, driest gauge and the spread
  across the property for the selected period.
- **Rainfall heatmap** — each gauge is placed on a Google Maps satellite
  basemap by its device location, with the rainfall surface between gauges
  estimated by inverse-distance weighting (the fill fades back to the imagery
  away from any gauge, where the estimate is least supported by data — the gauge
  readings are the source of truth).
- **Per-gauge table** — rain total, last-seen and reporting status per gauge.
- **Rainfall over time** — farm-average daily rainfall across the window.
- **Radar** — rain radar over the map, composited from the BOM radars listed
  in config (strongest reading where they overlap) when zoomed in, and BOM's
  national mosaic when zoomed out or outside their coverage. A time slider on the map steps
  through the selected window, moving the radar and each gauge's total (rain
  from the window start up to the slider) together.

**Full screen** (top right) opens the dashboard over the whole window, with a
taller map; Esc or the same button closes it.

Periods: **Today** (live, from each gauge's since-9am tag) · **7 days** ·
**30 days** (from each gauge's daily rainfall totals).

## How it works

The dashboard is a lightweight processor that does no per-device work — it
hosts the `RainfallDashboardWidget` remote component, keeps its own agent
online, and records BOM radar images. All rainfall aggregation runs client-side
in the widget.

Grant the dashboard its gauges by setting **Apps Installed** to the Analog Rain
Gauge app in the dashboard's config. The platform then populates a `DEVICE_MAP`
in the dashboard agent's deployment config (carrying each gauge's location and
its data-channel name), which the widget reads. Gauges need a **location** set
on the device to appear on the map; gauges without one still appear in the table
and the totals.

## BoM rainfall sites

The dashboard can also show Bureau of Meteorology rain gauges. Create a
**BoM Station** device for the site with its Rainfall station number set, and
grant it to the dashboard (add BoM Station to **Apps Installed**, or grant its
group). Each one appears as a square pin on the map and a row marked **BoM** in
the gauge table, with its rain over the selected window read from the BoM
Station's own history (one reading per 15 minutes on most feeds). A BoM Station
with no rain station, such as a river gauge, is left out.

BoM sites are usually off the property, so by default they stay out of the
average, wettest and driest tiles and the rainfall-over-time chart. Two
settings bring them in, each on its own: **Count BoM Sites In Summary Tiles**
and **Show BoM Sites In Rainfall Chart**. The map opens on every site, BoM's
included. Their history starts when the BoM Station was installed: BOM's feed only
holds the last few hours.

## BOM radar

Every 10 minutes (**Schedule**, advanced) the processor downloads any new radar
images from BOM's FTP feed (`/anon/gen/radar`) and stores each one as a message
on the dashboard's `bom_radar` channel, with the PNG attached. BOM keeps only
about two hours of images; the dashboard keeps them for **Keep Images (days)**
(7 by default; each image is written with that as its TTL, so the platform expires it), so radar can be played back over the 7-day view once it has run
that long. Images are 3–7 KB each, about 430 a day.

| Setting | Description | Default |
|---------|-------------|---------|
| **Show Radar** | Record radar and show it on the map | On |
| **Radar Sites** | BOM radar IDs to combine, comma-separated (e.g. `53, 69, 93` for Moree, Namoi, Brewarrina). Blank uses only the radar nearest the gauges that publishes the chosen range | Blank |
| **Radar Range** | Radius of the local image: 512, 256, 128 or 64 km (not every radar has 64 km) | 128 km |
| **National Mosaic** | Also record `IDR00004`, shown when zoomed out | On |
| **FTP Host / Username / Password** | BOM's anonymous feed by default; set for a Registered User feed | `ftp.bom.gov.au`, anonymous |

The widget decodes each image into BOM's intensity levels, lightly smooths
them (BOM draws the radar's bins as blocky cells), and draws the radar at
screen resolution on every zoom or pan, so rain edges stay smooth. Site images are
gnomonic, placed from BOM's corner coordinates
(`radar_transparencies/coordinates/IDRnnnX.map`). The national mosaic has no
published placement: it is Lambert conformal conic (18°S / 40°S, 134°E), with
its scale and origin fitted against the site images. It lines up to within a
pixel or two (about 8–17 km) along the east coast, and is about 25 km out in
south-west WA. The mosaic is only shown zoomed out, where that is under its own
8.5 km pixel size.

The anonymous FTP feed is published for personal use under BOM's copyright
notice; showing it to customers needs BOM's Registered User service, which the
FTP settings above support.

### Compositing radars

Each 5-minute slot is stored as one message holding every listed radar's image
for that slot (plus the national mosaic), so a week of several radars stays
around 2,000 messages. On the map, each screen pixel takes the strongest
reading of the listed radars that cover it (inside each radar's range circle),
falling back to the national mosaic where none does. Combining radars fills in
where one radar's beam is weak or blocked; BOM's images are lightly smoothed
and their 15 colour bands blended into a gradient. This is what makes
third-party radar maps (e.g. RainViewer, which also works from BOM's public
images) look better than a single BOM image.

The widget can still draw RainViewer tiles for the last ~2 hours
(`USE_RAINVIEWER` in `RainfallDashboardWidget.tsx`, off by default).
