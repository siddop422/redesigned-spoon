from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch_walk_mouse.py <path-to-main.cpp>")

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one {label} anchor; found {count}")
    source = source.replace(old, new, 1)

replace_once(
"""static void exitWalk() {
    if (!gState.walk) return;
    gState.walk = false;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    glfwSetInputMode(gState.window, GLFW_CURSOR, GLFW_CURSOR_NORMAL);
    gState.presetIdx = 0;
    const auto& pr = PRESETS[0];
    gState.dTheta = pr.theta; gState.dPhi = pr.phi; gState.dR = pr.r; gState.dTarget = pr.target;
}

static void startWalk() {
    // Do NOT stop playback, reset timeline, or clear cutaway/explode!
    gState.walk = true;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    gState.bob = 0.0f;
    gState.curFloorY = floorYAt(gState.px, gState.pz, gState.cargoDeck);
}
""",
"""static void lockWalkCursor() {
    if (!gState.window) return;
    // Capture and hide the pointer for continuous FPS-style mouse look.
    glfwSetInputMode(gState.window, GLFW_CURSOR, GLFW_CURSOR_DISABLED);
    if (glfwRawMouseMotionSupported()) {
        glfwSetInputMode(gState.window, GLFW_RAW_MOUSE_MOTION, GLFW_TRUE);
    }
    glfwGetCursorPos(gState.window, &gState.lastX, &gState.lastY);
    gState.dragTarget = DragNone;
}

static void unlockWalkCursor() {
    if (!gState.window) return;
    if (glfwRawMouseMotionSupported()) {
        glfwSetInputMode(gState.window, GLFW_RAW_MOUSE_MOTION, GLFW_FALSE);
    }
    glfwSetInputMode(gState.window, GLFW_CURSOR, GLFW_CURSOR_NORMAL);
    gState.dragTarget = DragNone;
}

static void exitWalk() {
    if (!gState.walk) return;
    gState.walk = false;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    unlockWalkCursor();
    gState.presetIdx = 0;
    const auto& pr = PRESETS[0];
    gState.dTheta = pr.theta; gState.dPhi = pr.phi; gState.dR = pr.r; gState.dTarget = pr.target;
}

static void startWalk() {
    // Do NOT stop playback, reset timeline, or clear cutaway/explode!
    gState.walk = true;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    gState.bob = 0.0f;
    gState.curFloorY = floorYAt(gState.px, gState.pz, gState.cargoDeck);
    lockWalkCursor();
}
""",
"walk enter/exit cursor handling"
)

replace_once(
"""    gState.pitch = -0.02f;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    gState.curFloorY = floorYAt(ws.x, ws.z, ws.cargoDeck);
}
""",
"""    gState.pitch = -0.02f;
    gState.vx = 0.0f;
    gState.vz = 0.0f;
    gState.curFloorY = floorYAt(ws.x, ws.z, ws.cargoDeck);
    lockWalkCursor();
}
""",
"walk-section cursor capture"
)

replace_once(
"""static void mouseButtonCallback(GLFWwindow* win, int button, int action, int /*mods*/) {
    if (button != GLFW_MOUSE_BUTTON_LEFT) return;
""",
"""static void mouseButtonCallback(GLFWwindow* win, int button, int action, int /*mods*/) {
    if (button != GLFW_MOUSE_BUTTON_LEFT) return;
    // Walk mode uses a captured pointer; HUD mouse interaction resumes on exit.
    if (gState.walk) return;
""",
"walk-mode mouse button handling"
)

replace_once(
"""static void cursorPosCallback(GLFWwindow* /*win*/, double x, double y) {
    if (gState.dragTarget == DragNone) return;
""",
"""static void cursorPosCallback(GLFWwindow* /*win*/, double x, double y) {
    // In Walk mode, every mouse movement steers the view; no button hold needed.
    if (gState.walk) {
        const float lookSensitivity = 0.0027f;
        float dx = static_cast<float>(x - gState.lastX);
        float dy = static_cast<float>(y - gState.lastY);
        gState.lastX = x;
        gState.lastY = y;
        gState.yaw -= dx * lookSensitivity;
        gState.pitch = std::max(-1.25f, std::min(1.25f, gState.pitch - dy * lookSensitivity));
        return;
    }
    if (gState.dragTarget == DragNone) return;
""",
"continuous walk mouse-look callback"
)

replace_once(
"""            "MOUSE DRAG : ORBIT / LOOK",
            "SCROLL     : ZOOM IN / OUT",
""",
"""            "MOUSE      : LOOK (LOCKED IN WALK)",
            "DRAG/SCROLL: ORBIT / ZOOM OUTSIDE WALK",
""",
"HUD control guide"
)

replace_once(
"""              << "  Mouse drag   : Orbit camera / Look   |   Scroll : Zoom\\n";
""",
"""              << "  Mouse        : Free look (captured) in Walk mode\\n"
              << "  Mouse drag   : Orbit camera outside Walk | Scroll : Zoom\\n"
              << "  Escape       : Unlock mouse and exit Walk mode\\n";
""",
"console help text"
)

path.write_text(source, encoding="utf-8")

readme = path.parent.parent / "README.md"
if readme.exists():
    text = readme.read_text(encoding="utf-8")
    text = text.replace(
        "Toggle **Walk Inside** mode (WASD + Shift + drag, `Esc` exits)",
        "Toggle **Walk Inside** mode (WASD + Shift; mouse is captured for free look; `Esc` unlocks and exits)"
    )
    text = text.replace(
        "| Mouse drag / Scroll | Orbit camera / zoom |",
        "| Mouse move in Walk mode | Look around (captured/locked pointer; no button hold needed) |\n| Mouse drag / Scroll outside Walk | Orbit camera / zoom |"
    )
    readme.write_text(text, encoding="utf-8")

print(f"Patched walk-mode mouse capture and continuous camera look: {path}")
