# Seedance 2.6 API — Python SDK & Developer Guide

[![Powered by MuAPI](https://img.shields.io/badge/Powered%20by-MuAPI-6366f1?style=flat-square)](https://muapi.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Status:** Seedance 2.6 is **live** on [MuAPI](https://muapi.ai/seedance-2.6) with six endpoints: text-to-video, image-to-video, first and last frame, reference-to-video, video edit and video extend. Generate 4–30 second clips at 720p, 1080p or 4K with native audio.

Developer guide for the **Seedance 2.6 API** through [MuAPI](https://muapi.ai/seedance-2.6). It follows the same async submit-and-poll workflow as [Seedance-2-API](https://github.com/Anil-matcha/Seedance-2-API). Get a key at [muapi.ai/access-keys](https://muapi.ai/access-keys).

## Endpoints

All endpoints are `POST https://api.muapi.ai/api/v1/<endpoint>` with an `x-api-key` header. Every mode is available on two routes: the standard endpoints `seedance-2.6-<mode>` (for example `seedance-2.6-text-to-video`) and the international route `seedance-2.6-intl-<mode>`, which takes the same parameters and is billed at the same rates. The table lists the international names; drop `intl-` for the standard route.

| Endpoint | Mode | Key inputs |
| --- | --- | --- |
| `seedance-2.6-intl-text-to-video` | Text to video | `prompt`, `aspect_ratio` |
| `seedance-2.6-intl-image-to-video` | Image to video | `prompt`, `image_url` |
| `seedance-2.6-intl-first-last-frame` | First and last frame | `prompt`, `images_list` (exactly 2: first, last) |
| `seedance-2.6-intl-reference-to-video` | Reference to video | `prompt`, `images_list` (≤10), `videos_list` (≤5), `audios_list` (≤5), `aspect_ratio` |
| `seedance-2.6-intl-video-edit` | Video edit | `prompt`, `video_url`, optional `images_list` (≤10), `audios_list` (≤5). Output keeps the source length |
| `seedance-2.6-intl-video-extend` | Video extend | `prompt`, `video_url`, `duration` (new footage) |

Common fields: `resolution` (`720p` default, `1080p`, `4k`), `duration` (4–30 seconds, default 5; not used by video edit), `generate_audio` (default `true`), `seed` (optional), `webhook_url` (optional). `aspect_ratio` accepts `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `21:9`. In reference prompts, refer to assets in order as `@Image1`, `@Video1`, `@Audio1`.

## Pricing

Billed per second of output. Standard and international endpoints carry a standing **5% off**: list price struck through, you pay the discounted rate.

| Resolution | No reference video | With reference / source video |
| --- | --- | --- |
| 720p | ~~$0.38/s~~ **$0.361/s** | ~~$0.23/s~~ **$0.2185/s** |
| 1080p | ~~$0.95/s~~ **$0.9025/s** | ~~$0.575/s~~ **$0.54625/s** |
| 4K | ~~$1.52/s~~ **$1.444/s** | ~~$0.92/s~~ **$0.874/s** |

- A 5-second 720p clip costs $1.805 (list $1.90); a 5-second 4K clip costs $7.22 (list $7.60).
- With reference or source video, the lower rate applies to both the billed reference footage and the output. Each reference clip counts at least 2 seconds, lengths are added and rounded up (capped at 30 seconds), and billed input is at least two thirds of the requested output.
- Reference images and audio add no charge.
- Video edit and video extend always bill the source video as reference footage.

## Quick start

```python
import os, time, requests

BASE = "https://api.muapi.ai/api/v1"
HEADERS = {"x-api-key": os.environ["MUAPI_API_KEY"], "Content-Type": "application/json"}

r = requests.post(f"{BASE}/seedance-2.6-intl-text-to-video", headers=HEADERS, json={
    "prompt": "A cinematic tracking shot through a city park after rain, soft cloudy light",
    "resolution": "1080p", "duration": 8, "aspect_ratio": "16:9", "generate_audio": True,
})
request_id = r.json()["request_id"]

while True:
    res = requests.get(f"{BASE}/predictions/{request_id}/result", headers=HEADERS).json()
    if res["status"] in ("completed", "failed"):
        break
    time.sleep(5)
print(res["outputs"][0])
```

Image to video, with an optional webhook instead of polling:

```python
requests.post(f"{BASE}/seedance-2.6-intl-image-to-video", headers=HEADERS, json={
    "prompt": "The camera slowly pushes in as leaves drift past",
    "image_url": "https://example.com/start.jpg",
    "resolution": "720p", "duration": 5,
    "webhook_url": "https://your-app.example.com/hooks/seedance",
})
```

See the [video generation guide](https://muapi.ai/docs/video-generation) for the full workflow.

## Relaxed-moderation tier

[Seedance-2.6-Spicy-API](https://github.com/Anil-matcha/Seedance-2.6-Spicy-API) covers the same six endpoints (`seedance-2.6-spicy-*`) with relaxed content moderation, priced 15% above the standard list price and without the 5% discount. See the [Seedance 2.6 Spicy page](https://muapi.ai/seedance-2.6-spicy).

## FAQ

**Is the Seedance 2.6 API available?** Yes. All six endpoints are live on MuAPI through one API key.

**What resolutions and durations are supported?** 720p, 1080p and 4K, with 4–30 second clips and native audio. There is no 480p tier.

**How do I get a Seedance 2.6 API key?** Create a MuAPI key at [muapi.ai/access-keys](https://muapi.ai/access-keys) and send it as the `x-api-key` header. One key works for every model.

## Related Projects

- [Seedance 2.6 on MuAPI](https://muapi.ai/seedance-2.6) — landing page
- [Seedance 2.6 Spicy on MuAPI](https://muapi.ai/seedance-2.6-spicy) — relaxed-moderation tier
- [MuAPI video generation guide](https://muapi.ai/docs/video-generation) — shared async workflow
- [MuAPI API keys](https://muapi.ai/access-keys) — create a key
- [Seedance-2.6-Spicy-API](https://github.com/Anil-matcha/Seedance-2.6-Spicy-API) — Spicy tier guide
- [seedance-2.6-mcp](https://github.com/Anil-matcha/seedance-2.6-mcp) — MCP server
- [seedance-2.6-comfyui](https://github.com/Anil-matcha/seedance-2.6-comfyui) — ComfyUI nodes
- [n8n-nodes-seedance26](https://github.com/Anil-matcha/n8n-nodes-seedance26) — n8n node
- [Seedance-3-API](https://github.com/Anil-matcha/Seedance-3-API) — Seedance 3 project
- [awesome-seedance-2.5-api-prompts](https://github.com/Anil-matcha/awesome-seedance-2.5-api-prompts) — Seedance 2.5 prompts
- [awesome-ai-video-models](https://github.com/Anil-matcha/awesome-ai-video-models) — video model hub

<sub>Keywords: Seedance 2.6, Seedance 2.6 API, Seedance 2.6 pricing, Seedance 2.6 4K, Seedance 2.6 API key, Seedance 2.6 vs Seedance 2.5.</sub>

> ⚠️ Output must comply with MuAPI's and the underlying provider's terms and applicable law.

## License

MIT. See [LICENSE](LICENSE).
