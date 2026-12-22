# Kling 4.5 (Kling 4.5 Preview) 2D Anime 4-Beat Sakuga Formula, Zero-VRAM ComfyUI Nodes & Pay-As-You-Go Cost Math (Dec 2026)

Why do vague `"epic anime fight"` prompts in **Kling 4.5** (`kling-4.5` / permanent alias `kling-4.5-preview`) turn into floaty "slow-motion Tai Chi", 3D CGI plastic face drift, or fighters swapping sides mid-cut?

After analyzing **553 real Kling 4.5 videos on X (178 Japanese anime creator clips)**, here is the verified **4-Beat Sakuga Anatomy Formula**, zero-VRAM **ComfyUI** node setup, and **480p-to-1080p `draft_task_id`** batch cost math.

- **Interactive 2D Anime & Sakuga Browser Studio (4 Original OC Keyframes + $0.20 Free Trial)**: https://apimodels.app/kling-4-5-anime
- **Zero-VRAM ComfyUI Custom Nodes (`apimodels/ComfyUI-Kling-4-5`)**: https://github.com/apimodels/ComfyUI-Kling-4-5
- **ComfyUI Local Setup & Open-Weights Reality Check**: https://apimodels.app/kling-4-5-comfyui
- **Higgsfield Kling 4.5 Pay-As-You-Go Alternative ($0.125 Draft vs Monthly Subscription)**: https://apimodels.app/compare/higgsfield-kling-4-5-alternative
- **Kling 4.5 vs HappyWan (Wan 4.0) vs Seedance 2.5 (45s Head-to-Head)**: https://apimodels.app/compare/kling-4-5-vs-happywan-vs-seedance-2-5

## 1. The 4-Beat 2D Sakuga Fight Formula (Copy-Paste Template)

```text
Style lock: 2D theatrical Japanese anime sakuga, hand-drawn key animation on 1s and 2s, crisp ink linework, flat cel shading, zero 3D CGI plastic look.
180-degree camera axis lock: [Character A] stays strictly on screen-left; [Character B] stays strictly on screen-right across every cut.
Beat 1 [Anticipation, 0-3s]: Low-angle crouch, center of gravity drops, thumb clicks katana guard open, raindrops trembling on steel.
Beat 2 [Speed-Ramp & 2D Smear Frames, 3-8s]: Explosive whip-pan dash with elongated 2D hand-drawn smear frames and water splash arcs crossing the courtyard in 3 frames.
Beat 3 [Monochrome Impact Frame, 8-11s]: 2-frame high-contrast black-and-white monochrome impact flash on blade collision, radial spark shockwave clearing rain.
Beat 4 [Follow-Through & Lip-Sync, 11-15s]: Tight close-up settle as haori snaps in wind, calm Japanese voice: "これが新時代の作画——一撃で決める！" with thunder and steel foley.
```

## 2. Sample-First (`draft_task_id`) Cost Math vs Blind 1080p Retries

On `POST https://api.apimodels.app/v1/video/generations`, 480p Sample Mode costs **$0.04165/s** (a 3s draft is **$0.125**, covered by the **$0.20** free signup credit), and upgrading ONLY your winning take within 14 days via `draft_task_id` costs **$0.16745/s** ($0.00 on failed tasks):

| Batch Scenario | 480p Draft Audition + 1× 1080p Upgrade | Direct 1080p Every Take | Savings |
| :--- | :---: | :---: | :---: |
| **3s Smoke Test (1 draft)** | **$0.125** *(covered by $0.20 free trial)* | $0.75 | **-74.0%** |
| **15s Scene (3 takes -> 1 HD master)** | **$4.39** (`$2.925` + `$3.75`) | $11.25 | **-40.7%** |
| **45s Full Scene (3 takes -> 1 HD master)** | **$20.025** (`$8.775` + `$11.25`) | $33.75 | **-40.7%** |
| **15s Commercial/Anime (10 takes -> 1 HD)** | **$8.76** (`$9.75` + `$3.75`) | $37.50 | **-64.0%** |
