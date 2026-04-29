def build_filter_graph(config: dict) -> str:
    width, height = config.get("target_resolution", "1920x1080").split("x")
    contrast = float(config.get("contrast", 1.08))
    saturation = float(config.get("saturation", 1.12))
    gamma = float(config.get("gamma", 1.0))
    parts = [
        f"scale={width}:{height}:flags=lanczos",
        "hqdn3d=1.5:1.5:6:6",
        "unsharp=5:5:0.8:3:3:0.4",
        f"eq=contrast={contrast}:saturation={saturation}:gamma={gamma}",
    ]
    return ",".join(parts)
