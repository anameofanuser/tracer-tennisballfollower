"""OpenCV HUD helpers for detection preview windows."""

import cv2

STATE_COLORS = {
    "SEARCH": (0, 255, 255),
    "TRACK": (0, 255, 0),
    "STOP": (0, 0, 255),
}

HUD_TEXT_COLOR = (255, 255, 255)
BOX_COLOR = (0, 255, 0)
LABEL_COLOR = (0, 255, 255)


def draw_text_outline(
    img,
    text,
    org,
    font_scale,
    color,
    thickness=2,
    font=cv2.FONT_HERSHEY_SIMPLEX,
):
    x, y = org
    cv2.putText(img, text, (x, y), font, font_scale, (0, 0, 0), thickness + 4, cv2.LINE_AA)
    cv2.putText(img, text, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)


def parse_follower_state(debug_text: str) -> str:
    text = (debug_text or "").strip()
    if text.startswith("[") and "]" in text:
        return text[1 : text.index("]")]
    return ""


def draw_detections(frame, detections):
    vis = frame.copy()
    for det in detections:
        cv2.rectangle(
            vis,
            (det["xmin"], det["ymin"]),
            (det["xmax"], det["ymax"]),
            BOX_COLOR,
            3,
        )
        label = f"{det['class_name']} {det['score']:.2f}"
        draw_text_outline(
            vis,
            label,
            (det["xmin"], max(24, det["ymin"] - 8)),
            0.75,
            LABEL_COLOR,
            2,
        )
    return vis


def draw_preview_hud(vis, *, fps, det_count, provider, follower_debug=""):
    h, w = vis.shape[:2]
    state = parse_follower_state(follower_debug)
    state_color = STATE_COLORS.get(state, (255, 255, 255))

    detail = (follower_debug or "").strip()
    panel_h = 118 if detail else 90
    if panel_h > h:
        panel_h = h

    overlay = vis.copy()
    cv2.rectangle(overlay, (0, 0), (w, panel_h), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.6, vis, 0.4, 0, vis)

    y = 34
    if state:
        draw_text_outline(vis, state, (12, y), 1.5, state_color, 3)
        y += 44
    else:
        draw_text_outline(vis, "DETECT", (12, y), 1.2, HUD_TEXT_COLOR, 2)
        y += 38

    draw_text_outline(
        vis,
        f"FPS {fps:.1f}   det={det_count}   {provider}   q=quit",
        (12, y),
        0.8,
        HUD_TEXT_COLOR,
        2,
    )
    y += 30

    if detail:
        if len(detail) > 100:
            detail = detail[:97] + "..."
        draw_text_outline(vis, detail, (12, y), 0.58, (180, 255, 180), 1)

    return vis
