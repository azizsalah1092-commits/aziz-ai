"""Small Python client for Wan 3 and HappyHorse 1.1 video generation via MuAPI.

Covers the dedicated HappyWan, HappyWan Prime, HappyWan Spicy and HappyWan Prime Spicy endpoints (text, image and
reference to video, video edit and extend, up to 45-second clips) plus the Wan 3.0 and HappyHorse 1.1 model
families they build on.
"""

import os
import time

import requests


class HappyWanAPI:
    """Submit Wan 3 / HappyHorse 1.1 video jobs and poll their results."""

    def __init__(self, api_key=None, base_url="https://api.muapi.ai/api/v1"):
        self.api_key = api_key or os.environ.get("MUAPI_API_KEY")
        if not self.api_key:
            raise ValueError("Set MUAPI_API_KEY or pass api_key to HappyWanAPI")
        self.base_url = base_url.rstrip("/")
        self.headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}

    def _submit(self, route, payload):
        response = requests.post(
            f"{self.base_url}/{route}", headers=self.headers, json=payload, timeout=60
        )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _hw_route(mode, prime, spicy=False):
        # prime=True + spicy=True selects the HappyWan Prime Spicy tier (happywan-prime-spicy-*)
        tier = "prime-spicy-" if prime and spicy else "prime-" if prime else "spicy-" if spicy else ""
        return f"happywan-{tier}{mode}"

    @staticmethod
    def _apply_4k(payload, resolution, dynamic_range, prime):
        """4K output (SDR or HDR) is available on HappyWan Prime and Prime Spicy only; HDR needs resolution="4K"."""
        if resolution == "4K" and not prime:
            raise ValueError('resolution="4K" is only available on HappyWan Prime (prime=True), including Prime Spicy (prime=True, spicy=True)')
        if dynamic_range is not None:
            if dynamic_range not in ("sdr", "hdr"):
                raise ValueError('dynamic_range must be "sdr" or "hdr"')
            if resolution != "4K":
                raise ValueError('dynamic_range requires resolution="4K" (HDR is 4K only)')
            payload["dynamic_range"] = dynamic_range
        return payload

    @staticmethod
    def _check_duration(duration):
        if duration != -1 and not 2 <= duration <= 45:
            raise ValueError("duration must be -1 (model chooses) or 2-45 seconds")

    def happywan_text_to_video(self, prompt, resolution="720p", duration=5, aspect_ratio="16:9", audio=True, dynamic_range=None, prime=False, spicy=False):
        """Submit a HappyWan text-to-video job (2-45 s). Set prime=True for HappyWan Prime (adds resolution="4K" with dynamic_range="sdr"/"hdr"; aspect_ratio "UHD"/"DCI" at 4K), spicy=True for HappyWan Spicy (+15%), or both for HappyWan Prime Spicy (Prime +15%)."""
        self._check_duration(duration)
        payload = self._apply_4k({"prompt": prompt, "resolution": resolution, "duration": duration, "aspect_ratio": aspect_ratio, "audio": audio}, resolution, dynamic_range, prime)
        return self._submit(self._hw_route("text-to-video", prime, spicy), payload)

    def happywan_image_to_video(self, image_url, prompt="", last_image=None, resolution="720p", duration=5, aspect_ratio="adaptive", audio=True, dynamic_range=None, prime=False, spicy=False):
        """Animate a first frame, optionally ending on `last_image` (2-45 s)."""
        self._check_duration(duration)
        payload = {"image_url": image_url, "prompt": prompt, "resolution": resolution, "duration": duration, "aspect_ratio": aspect_ratio, "audio": audio}
        if last_image:
            payload["last_image"] = last_image
        self._apply_4k(payload, resolution, dynamic_range, prime)
        return self._submit(self._hw_route("image-to-video", prime, spicy), payload)

    def happywan_reference_to_video(self, prompt, images_list=None, videos_list=None, audios_list=None, resolution="720p", duration=5, aspect_ratio="adaptive", audio=True, dynamic_range=None, prime=False, spicy=False):
        """Reference-to-video: up to 10 images, 5 videos and 5 audio files (cite as Image1, Video1, Audio1)."""
        images_list, videos_list, audios_list = images_list or [], videos_list or [], audios_list or []
        if not (images_list or videos_list or audios_list):
            raise ValueError("Provide at least one reference image, video or audio URL")
        if len(images_list) > 10 or len(videos_list) > 5 or len(audios_list) > 5:
            raise ValueError("Limits: 10 images, 5 videos, 5 audio files")
        self._check_duration(duration)
        payload = {"prompt": prompt, "resolution": resolution, "duration": duration, "aspect_ratio": aspect_ratio, "audio": audio}
        for key, value in (("images_list", images_list), ("videos_list", videos_list), ("audios_list", audios_list)):
            if value:
                payload[key] = value
        self._apply_4k(payload, resolution, dynamic_range, prime)
        return self._submit(self._hw_route("reference-to-video", prime, spicy), payload)

    def happywan_video_edit(self, video_url, prompt, resolution="720p", audio=True, dynamic_range=None, prime=False, spicy=False):
        """Edit an existing video with a text instruction (output keeps the source length)."""
        payload = self._apply_4k({"video_url": video_url, "prompt": prompt, "resolution": resolution, "audio": audio}, resolution, dynamic_range, prime)
        return self._submit(self._hw_route("video-edit", prime, spicy), payload)

    def happywan_extend(self, video_url, prompt="", duration=5, resolution="720p", audio=True, dynamic_range=None, prime=False, spicy=False):
        """Continue an existing video for 2-45 more seconds."""
        self._check_duration(duration)
        payload = self._apply_4k({"video_url": video_url, "prompt": prompt, "duration": duration, "resolution": resolution, "audio": audio}, resolution, dynamic_range, prime)
        return self._submit(self._hw_route("extend", prime, spicy), payload)

    def wan_text_to_video(self, prompt, resolution="720p", duration=5):
        """Submit a Wan 3.0 text-to-video job."""
        return self._submit(
            "wan3.0-text-to-video",
            {"prompt": prompt, "resolution": resolution, "duration": duration},
        )

    def wan_image_to_video(
        self, image_url, prompt="", last_image=None, resolution="720p", duration=5
    ):
        """Submit a Wan 3.0 image-to-video job (start image, optional end image)."""
        payload = {
            "prompt": prompt,
            "image_url": image_url,
            "resolution": resolution,
            "duration": duration,
        }
        if last_image:
            payload["last_image"] = last_image
        return self._submit("wan3.0-image-to-video", payload)

    def wan_reference_to_video(
        self,
        prompt,
        images_list=None,
        videos_list=None,
        audios_list=None,
        resolution="720p",
        duration=5,
    ):
        """Submit a Wan 3.0 reference-to-video job (up to 10 images, 5 videos, 5 audio)."""
        payload = {"prompt": prompt, "resolution": resolution, "duration": duration}
        if images_list:
            payload["images_list"] = images_list
        if videos_list:
            payload["videos_list"] = videos_list
        if audios_list:
            payload["audios_list"] = audios_list
        return self._submit("wan3.0-reference-to-video", payload)

    def happy_horse_text_to_video(
        self, prompt, aspect_ratio="16:9", duration=5, resolution="720p"
    ):
        """Submit a HappyHorse 1.1 text-to-video job."""
        return self._submit(
            "happy-horse-1.1-text-to-video",
            {
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "duration": duration,
                "resolution": resolution,
            },
        )

    def reference_to_video(
        self, prompt, images_list, aspect_ratio="16:9", duration=5, resolution="720p"
    ):
        """Submit a HappyHorse 1.1 reference-to-video job (1-9 public image URLs)."""
        if not images_list or len(images_list) > 9:
            raise ValueError("images_list must contain between 1 and 9 image URLs")
        return self._submit(
            "happy-horse-1.1-reference-to-video",
            {
                "prompt": prompt,
                "images_list": images_list,
                "aspect_ratio": aspect_ratio,
                "duration": duration,
                "resolution": resolution,
            },
        )

    def image_to_video(
        self, images_list, prompt="", aspect_ratio="16:9", duration=5, resolution="720p"
    ):
        """Submit a HappyHorse 1.1 image-to-video job."""
        if not images_list:
            raise ValueError("images_list must contain at least one image URL")
        return self._submit(
            "happy-horse-1.1-image-to-video",
            {
                "images_list": images_list,
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "duration": duration,
                "resolution": resolution,
            },
        )

    def video_edit(self, video_url, prompt, audio_setting="origin", resolution="1080p"):
        """Submit a HappyHorse 1.1 natural-language video-edit job."""
        return self._submit(
            "happy-horse-1.1-video-edit",
            {
                "video_url": video_url,
                "prompt": prompt,
                "audio_setting": audio_setting,
                "resolution": resolution,
            },
        )

    def get_result(self, request_id):
        response = requests.get(
            f"{self.base_url}/predictions/{request_id}/result",
            headers={"x-api-key": self.api_key},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()

    def wait_for_completion(self, request_id, timeout=900, poll_interval=3):
        """Poll until completion or failure; return the final response JSON."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = self.get_result(request_id)
            status = result.get("status")
            if status == "completed":
                return result
            if status == "failed":
                raise RuntimeError(result)
            time.sleep(poll_interval)
        raise TimeoutError(f"Generation {request_id} did not finish within {timeout}s")
