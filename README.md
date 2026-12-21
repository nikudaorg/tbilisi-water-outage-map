# Tbilisi Water Outage Map

A static map of water-outage notices in Tbilisi, with a Python pipeline for matching notices to streets and districts.

```sh
python3 -m http.server 8000 --directory site
```

Open http://localhost:8000. Included data is a historical snapshot, not a live outage feed. Notice sources: [WETbilisi](https://t.me/WETbilisi) / GWP; map data: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). See [pipeline notes](docs/pipeline.md) to rebuild the dataset.
