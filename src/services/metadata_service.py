"""EXIF metadata extraction and stripping."""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS


def _to_serialisable(value: Any) -> Any:
    """Coerce EXIF values (bytes, IFDRational, tuples) to JSON-friendly types."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, Fraction):
        return float(value)
    if hasattr(value, "numerator") and hasattr(value, "denominator"):
        return float(value) if value.denominator else 0.0
    if isinstance(value, (tuple, list)):
        return [_to_serialisable(v) for v in value]
    return value


def _parse_gps(gps_ifd: dict) -> dict[str, Any]:
    """Decode the GPS IFD into named fields and a decimal lat/lng."""
    gps: dict[str, Any] = {}
    for key, val in gps_ifd.items():
        name = GPSTAGS.get(key, key)
        gps[name] = _to_serialisable(val)

    def _dms_to_deg(dms, ref) -> float | None:
        try:
            d, m, s = (float(x) for x in dms)
            deg = d + m / 60.0 + s / 3600.0
            if ref in ("S", "W"):
                deg = -deg
            return round(deg, 6)
        except Exception:  # noqa: BLE001
            return None

    if "GPSLatitude" in gps and "GPSLongitude" in gps:
        lat = _dms_to_deg(gps["GPSLatitude"], gps.get("GPSLatitudeRef"))
        lng = _dms_to_deg(gps["GPSLongitude"], gps.get("GPSLongitudeRef"))
        if lat is not None and lng is not None:
            gps["coordinates"] = {"latitude": lat, "longitude": lng}
    return gps


def extract_metadata(image: Image.Image) -> dict[str, Any]:
    """Return a structured dict of basic properties plus EXIF/GPS data."""
    info: dict[str, Any] = {
        "width": image.width,
        "height": image.height,
        "format": image.format,
        "mode": image.mode,
        "exif": {},
        "gps": {},
    }

    exif = getattr(image, "getexif", lambda: None)()
    if not exif:
        return info

    for tag_id, value in exif.items():
        name = TAGS.get(tag_id, str(tag_id))
        if name == "GPSInfo":
            try:
                info["gps"] = _parse_gps(exif.get_ifd(tag_id))
            except Exception:  # noqa: BLE001
                info["gps"] = {}
        else:
            info["exif"][name] = _to_serialisable(value)

    # Surface a few commonly requested fields at the top level.
    for friendly, tag in (
        ("camera_make", "Make"),
        ("camera_model", "Model"),
        ("lens", "LensModel"),
        ("iso", "ISOSpeedRatings"),
        ("shutter_speed", "ExposureTime"),
        ("aperture", "FNumber"),
        ("focal_length", "FocalLength"),
        ("datetime", "DateTimeOriginal"),
    ):
        if tag in info["exif"]:
            info[friendly] = info["exif"][tag]

    return info


def strip_metadata(image: Image.Image) -> Image.Image:
    """Return a copy of the image with all EXIF/metadata removed."""
    data = list(image.getdata())
    clean = Image.new(image.mode, image.size)
    clean.putdata(data)
    return clean
