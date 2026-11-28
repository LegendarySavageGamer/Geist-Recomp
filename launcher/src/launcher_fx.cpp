// Living art for the v2.00 launcher background (assets/fx, skin.ini fx=1).
//
// Everything here animates the picture that is already there; nothing is redrawn in a new
// style. The layers were cut from background.png by tools/make_launcher_fx.py:
//   title.png        the GEIST letters (a shimmer runs across them, letter by letter)
//   windows.png      the observatory's lit windows (the lights fail now and then)
//   rotor_patch.png  the sky behind the painted rotor blades (the rotors spin instead)
//   spirit_*.png     the three red spirits, and spirit_patch.png, the mist behind them
//   smoke0..2.png    soft smoke puffs (drifting blue smoke)
// Positions are the background picture's own pixels (1672 x 941), as in skin.ini.
#include "launcher_fx.h"
#include "ui.h"
#include <cmath>
#include <cstdint>
#include <fstream>
#include <string>
#include <vector>
#include "stb_image.h"

namespace fx {
namespace {
struct Layer { SDL_Texture* tex = nullptr; float x0 = 0, y0 = 0, x1 = 0, y1 = 0; };
bool g_on = false;
SDL_Texture* g_bg = nullptr;
float g_bw = 1672, g_bh = 941, g_sx = 1, g_sy = 1;
Layer g_fog[2], g_title, g_windows, g_rotor, g_spatch, g_spirit[3], g_smoke[3], g_orbit_patch, g_john;
const float kPi = 3.14159265f;


std::vector<unsigned char> read_all(const std::string& p) {
    std::ifstream f(p, std::ios::binary);
    return std::vector<unsigned char>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}
bool load(SDL_Renderer* r, const std::string& path, Layer& l, float x0, float y0) {
    auto b = read_all(path);
    if (b.empty()) return false;
    int w, h, n;
    unsigned char* px = stbi_load_from_memory(b.data(), (int)b.size(), &w, &h, &n, 4);
    if (!px) return false;
    l.tex = SDL_CreateTexture(r, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STATIC, w, h);
    SDL_UpdateTexture(l.tex, nullptr, px, w * 4);
    SDL_SetTextureScaleMode(l.tex, SDL_ScaleModeLinear);
    SDL_SetTextureBlendMode(l.tex, SDL_BLENDMODE_BLEND);
    stbi_image_free(px);
    l.x0 = x0; l.y0 = y0; l.x1 = x0 + w; l.y1 = y0 + h;
    return true;
}
// picture pixels -> window (logical) units
inline float X(float x) { return x * g_sx; }
inline float Y(float y) { return y * g_sy; }
void put(SDL_Renderer* r, const Layer& l, float dx = 0, float dy = 0, Uint8 alpha = 255) {
    if (!l.tex) return;
    SDL_SetTextureAlphaMod(l.tex, alpha);
    SDL_FRect d = {X(l.x0 + dx), Y(l.y0 + dy), X(l.x1) - X(l.x0), Y(l.y1) - Y(l.y0)};
    SDL_RenderCopyF(r, l.tex, nullptr, &d);
}
void glow(SDL_Renderer* r, float x, float y, float rad, Color c) { ui::glow(r, X(x), Y(y), rad * g_sx, c); }
Uint8 u8(float v) { return (Uint8)std::fmax(0.0f, std::fmin(255.0f, v)); }
// A repeatable 0..1 random number per (event, salt).
float hash01(uint32_t a, uint32_t b) {
    uint32_t h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA77u;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
    return (h & 0xFFFFFF) / 16777215.0f;
}
// Rare events (window lights, Volks): the n-th happens at a time 30..60 s after the one
// before; returns how far into the current one we are (seconds), or -1.
float rare_event(float t, uint32_t salt, float first) {
    float at = first;
    for (uint32_t n = 0; n < 100000; n++) {
        const float next = at + 30.0f + 30.0f * hash01(n, salt);
        if (t < next) return t - at;
        at = next;
    }
    return -1;
}


// ---------------------------------------------------------------- smoke
void smoke(SDL_Renderer* r, float t) {
    // Banks of fog rolling along the bottom of the picture: seamless fog strips (fog0/fog1)
    // sliding past at different speeds, so the smoke billows and drifts without ever stopping.
    struct Bank { int tex; float speed, y, h, a, bob; Uint8 cr, cg, cb; bool add, flip; };
    static const Bank K[] = {
        {0, 26.0f, 690, 200, 165, 6, 165, 190, 220, false, false},
        {1, 41.0f, 712, 180, 120, 9, 185, 205, 230, false, true},
        {0, 17.0f, 660, 230, 70, 5, 70, 140, 255, true, true},    // lit blue from the scene
    };
    for (const Bank& k : K) {
        Layer& l = g_fog[k.tex];
        if (!l.tex) continue;
        const float tw = 1024.0f * (k.h / 256.0f) * 1.7f;             // one strip's width, picture px
        const float off = std::fmod(t * k.speed, tw);
        const float y = k.y + std::sin(t * 0.35f + k.speed) * k.bob;
        SDL_SetTextureBlendMode(l.tex, k.add ? SDL_BLENDMODE_ADD : SDL_BLENDMODE_BLEND);
        SDL_SetTextureColorMod(l.tex, k.cr, k.cg, k.cb);
        SDL_SetTextureAlphaMod(l.tex, u8(k.a));
        int lw = 0, lh = 0;
        SDL_QueryTexture(l.tex, nullptr, nullptr, &lw, &lh);
        const SDL_Rect src = {1, 0, lw - 2, lh};   // inside the edge texels: the strips meet without a seam
        for (float x = -off; x < g_bw; x += tw) {
            SDL_FRect d = {X(x), Y(y), X(x + tw) - X(x), Y(k.h)};
            SDL_RenderCopyExF(r, l.tex, &src, &d, 0, nullptr, k.flip ? SDL_FLIP_HORIZONTAL : SDL_FLIP_NONE);
        }
        SDL_SetTextureBlendMode(l.tex, SDL_BLENDMODE_BLEND);
    }
}

// ---------------------------------------------------------------- helicopters
void rotor(SDL_Renderer* r, float t, float hx, float hy, float a, float b, float tilt, int blades, float rps, float w) {
    const float ct = std::cos(tilt), st = std::sin(tilt);
    auto at = [&](float th, float k) { const float ex = std::cos(th) * a * k, ey = std::sin(th) * b * k;
                                       return SDL_FPoint{X(hx + ex * ct - ey * st), Y(hy + ex * st + ey * ct)}; };
    // the blur disc of the turning blades
    std::vector<SDL_FPoint> disc;
    for (int i = 0; i < 40; i++) disc.push_back(at(i * 2 * kPi / 40, 1.0f));
    ui::poly(r, disc, {16, 22, 30, 34});
    const float base = t * rps * 2 * kPi;
    for (int k = 0; k < blades; k++)
        for (int g = 0; g < 4; g++) {   // each blade with its motion trail
            const float th = base + k * 2 * kPi / blades - g * 0.16f;
            SDL_FPoint p = at(th, 1.0f), c = at(th, 0.0f);
            ui::line(r, c.x, c.y, p.x, p.y, w * g_sx * (g == 0 ? 1.0f : 1.6f), {10, 14, 20, (Uint8)(g == 0 ? 150 : 60 / g)});
        }
    ui::glow(r, X(hx), Y(hy), 4 * g_sx, {40, 60, 80, 60});
}

// ---------------------------------------------------------------- the observatory lights
void windows(SDL_Renderer* r, float t) {
    const float e = rare_event(t, 11, 18.0f);   // first one 18 s in, then every 30..60 s
    if (e < 0 || e > 2.2f) return;
    // a stutter: off, back, off, a weak return, off, then on again
    static const float seq[][2] = {{0.00f, 1.0f}, {0.10f, 0.0f}, {0.18f, 0.9f}, {0.40f, 0.2f}, {0.52f, 1.0f},
                                    {0.95f, 0.6f}, {1.05f, 1.0f}, {1.70f, 0.0f}, {2.2f, 0.0f}};
    float dark = 0;
    for (int i = 0; i + 1 < 9; i++) if (e >= seq[i][0] && e < seq[i + 1][0]) dark = seq[i][1];
    put(r, g_windows, 0, 0, u8(235 * dark));
}

// ---------------------------------------------------------------- the red spirits
void spirits(SDL_Renderer* r, float t) {
    if (!g_spatch.tex) return;
    put(r, g_spatch);
    static const float ph[3] = {0.0f, 2.1f, 4.0f}, sp[3] = {0.50f, 0.42f, 0.57f};
    static const float eye[3][4] = {{1427, 511, 1437, 511}, {1499, 495, 1511, 495}, {1577, 506, 1587, 506}};
    static const float chest[3][2] = {{1433, 558}, {1505, 550}, {1584, 548}};
    float dy[3];
    for (int i = 0; i < 3; i++) dy[i] = 4.0f * std::sin(t * sp[i] + ph[i]) + 1.2f * std::sin(t * sp[i] * 2.3f + ph[i]);
    for (int i : {0, 2, 1}) {   // the middle one stands in front
        // the red aura behind
        const float pulse = 0.5f + 0.5f * std::sin(t * 1.1f + ph[i]);
        const float cx = (g_spirit[i].x0 + g_spirit[i].x1) * 0.5f, cy = g_spirit[i].y0 + 70 + dy[i];
        glow(r, cx, cy, 78, {255, 40, 30, u8(26 + 22 * pulse)});
        put(r, g_spirit[i], 0, dy[i]);
        glow(r, cx, g_spirit[i].y0 + 22 + dy[i], 30, {255, 60, 40, u8(28 + 26 * pulse)});
        for (int k = 0; k < 2; k++) {
            glow(r, eye[i][k * 2], eye[i][k * 2 + 1] + dy[i], 7, {255, 70, 50, u8(150 + 90 * pulse)});
            glow(r, eye[i][k * 2], eye[i][k * 2 + 1] + dy[i], 2.5f, {255, 220, 200, u8(120 + 100 * pulse)});
        }
        glow(r, chest[i][0], chest[i][1] + dy[i], 22, {255, 120, 60, u8(40 + 50 * pulse)});
        glow(r, chest[i][0], chest[i][1] + dy[i], 6, {255, 230, 190, u8(90 + 90 * pulse)});
    }
}

// ---------------------------------------------------------------- Volks
// Every 30..60 s, for about two seconds, the corner of his mouth lifts into a slight smirk.
void volks(SDL_Renderer* r, float t) {
    if (!g_bg) return;
    const float e = rare_event(t, 23, 26.0f);
    if (e < 0 || e > 2.9f) return;
    auto ss = [](float x) { x = std::fmax(0.0f, std::fmin(1.0f, x)); return x * x * (3 - 2 * x); };
    const float k = ss(e / 0.55f) * (1.0f - ss((e - 2.2f) / 0.7f));
    if (k <= 0.001f) return;
    const float x0 = 684, y0 = 200, x1 = 792, y1 = 272;
    const int nx = 18, ny = 12;
    std::vector<SDL_Vertex> v;
    for (int j = 0; j <= ny; j++)
        for (int i = 0; i <= nx; i++) {
            const float x = x0 + (x1 - x0) * i / nx, y = y0 + (y1 - y0) * j / ny;
            auto g = [&](float cx, float cy, float s) { const float d2 = ((x - cx) * (x - cx) + (y - cy) * (y - cy)) / (s * s); return std::exp(-d2); };
            const float gc = g(737, 236, 9.0f), gk = g(746, 222, 14.0f);
            const float dx = 2.2f * k * gc, dy = -5.6f * k * gc - 2.0f * k * gk;
            SDL_Vertex q;
            q.position = {X(x + dx), Y(y + dy)};
            q.color = {255, 255, 255, 255};
            q.tex_coord = {x / g_bw, y / g_bh};
            v.push_back(q);
        }
    std::vector<int> idx;
    for (int j = 0; j < ny; j++)
        for (int i = 0; i < nx; i++) {
            const int a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
            idx.insert(idx.end(), {a, b, d, a, d, c});
        }
    SDL_RenderGeometry(r, g_bg, v.data(), (int)v.size(), idx.data(), (int)idx.size());
}

// ---------------------------------------------------------------- the ghost's orbs
void orbs(SDL_Renderer* r, float t, bool front) {
    const float cx = 1133, cy = 250;
    struct Orbit { float a, b, tilt, w, ph, size; };
    static const Orbit O[] = {{285, 70, -0.30f, 0.55f, 0.0f, 1.0f}, {240, 58, 0.26f, -0.68f, 2.0f, 0.85f},
                              {290, 80, -0.45f, 0.42f, 4.1f, 0.9f}, {205, 52, 0.70f, 0.80f, 1.0f, 0.7f}};
    for (const Orbit& o : O) {
        const float ct = std::cos(o.tilt), st = std::sin(o.tilt);
        auto pos = [&](float th, float& x, float& y, float& z) {
            const float ex = std::cos(th) * o.a, ey = std::sin(th) * o.b;
            x = cx + ex * ct - ey * st; y = cy + ex * st + ey * ct; z = std::sin(th);   // z > 0: in front of the ghost
        };
        const float th = t * o.w + o.ph;
        float x, y, z;
        pos(th, x, y, z);
        if (!front) {   // the orbit itself, a faint line of light (drawn once, behind everything)
            float px, py, pz;
            pos(0, px, py, pz);
            for (int i = 1; i <= 72; i++) {
                float qx, qy, qz;
                pos(i * 2 * kPi / 72, qx, qy, qz);
                const float a = 16 + 14 * (0.5f + 0.5f * qz);
                ui::line(r, X(px), Y(py), X(qx), Y(qy), 1.6f * g_sx, {255, 120, 70, u8(a)});
                px = qx; py = qy;
            }
        }
        if ((z > 0) != front) continue;
        const float depth = 0.5f + 0.5f * z;               // 0 behind .. 1 in front
        const float sc = o.size * (0.65f + 0.55f * depth);
        const float dim = 0.35f + 0.65f * depth;
        // the comet tail along the orbit
        for (int g = 30; g >= 1; g--) {
            float tx, ty, tz;
            pos(th - (o.w > 0 ? 1 : -1) * g * 0.03f, tx, ty, tz);
            const float f = 1.0f - g / 31.0f;
            glow(r, tx, ty, 16 * sc * (0.4f + 0.6f * f), {255, 110, 50, u8(95 * f * dim)});
        }
        glow(r, x, y, 56 * sc, {255, 90, 40, u8(80 * dim)});
        glow(r, x, y, 22 * sc, {255, 170, 90, u8(220 * dim)});
        glow(r, x, y, 8 * sc, {255, 245, 220, u8(255 * dim)});
    }
}
void ghost_core(SDL_Renderer* r, float t) {
    // his life source: a heartbeat, two pulses and a rest
    const float ph = std::fmod(t, 1.25f);
    auto beat = [](float x, float m, float w) { const float d = (x - m) / w; return std::exp(-d * d); };
    const float p = std::fmin(1.0f, beat(ph, 0.10f, 0.07f) + 0.75f * beat(ph, 0.34f, 0.08f));
    glow(r, 1133, 248, 120, {255, 110, 50, u8(35 + 55 * p)});
    glow(r, 1133, 248, 55, {255, 170, 90, u8(80 + 120 * p)});
    glow(r, 1133, 248, 20, {255, 245, 220, u8(150 + 105 * p)});
    glow(r, 1120, 95, 60, {80, 170, 255, u8(18 + 18 * (0.5f + 0.5f * std::sin(t * 0.9f + 1)))});   // the head's light
}

// ---------------------------------------------------------------- the soldier's rifle
void muzzle(SDL_Renderer* r, float t) {
    // automatic fire: a round every 0.11 s, without pause
    const int n = (int)(t / 0.11f);
    {
        const float on = t - n * 0.11f;
        if (on > 0.05f) return;
        const float k = (1.0f - on / 0.05f) * (0.75f + 0.25f * hash01(n, 3));
        const int burst = n, s = 0;
        const float mx = 656, my = 628;
        glow(r, mx + 8, my - 1, 60, {255, 170, 80, u8(60 * k)});          // light on the scene
        glow(r, mx + 10, my - 1, 22, {255, 200, 120, u8(220 * k)});
        glow(r, mx + 22, my - 2, 12, {255, 240, 200, u8(255 * k)});
        glow(r, mx + 4, my, 7, {255, 255, 240, u8(255 * k)});
        ui::line(r, X(mx), Y(my), X(mx + 40 + 12 * hash01(burst * 8 + s, 9)), Y(my - 3), 3 * g_sx, {255, 220, 150, u8(150 * k)});
    }
}

// ---------------------------------------------------------------- GEIST
void title(SDL_Renderer* r, float t) {
    if (!g_title.tex) return;
    // a pulse over the whole word, and a light that runs across it, letter by letter
    const float pulse = 0.5f + 0.5f * std::sin(t * 1.4f);
    const float period = 4.2f, run = 2.6f, ph = std::fmod(t, period);
    const float band = ph < run ? 90.0f + (620.0f - 90.0f) * (ph / run) : -1000.0f;
    static const float letters[5] = {162, 272, 367, 456, 532};
    SDL_SetTextureBlendMode(g_title.tex, SDL_BLENDMODE_ADD);
    SDL_SetTextureColorMod(g_title.tex, 190, 228, 255);
    const int tw = (int)(g_title.x1 - g_title.x0), th = (int)(g_title.y1 - g_title.y0), step = 4;
    for (int sx = 0; sx < tw; sx += step) {
        const float px = g_title.x0 + sx + step * 0.5f;
        const float d = (px - band) / 38.0f;
        const float a = 85 + 60 * pulse + 230 * std::exp(-d * d);
        SDL_SetTextureAlphaMod(g_title.tex, u8(a));
        SDL_Rect src = {sx, 0, step, th};
        SDL_FRect dst = {X(g_title.x0 + sx), Y(g_title.y0), X(step), Y(th)};
        SDL_RenderCopyF(r, g_title.tex, &src, &dst);
    }
    SDL_SetTextureBlendMode(g_title.tex, SDL_BLENDMODE_BLEND);
    for (float lx : letters) {   // each letter lights up as the run passes it
        const float d = (lx - band) / 45.0f, k = std::exp(-d * d);
        glow(r, lx, 162, 62, {90, 170, 255, u8(22 + 18 * pulse + 110 * k)});
    }
}
}  // namespace

bool init(SDL_Renderer* r, const std::string& dir, SDL_Texture* bg, int bw, int bh, int win_w, int win_h) {
    g_on = false;
    g_bg = bg; g_bw = (float)bw; g_bh = (float)bh;
    g_sx = win_w / g_bw; g_sy = win_h / g_bh;
    const std::string d = dir + "/fx/";
    // where each layer sits in the picture (written by tools/make_launcher_fx.py)
    std::ifstream f(d + "layers.txt");
    std::string name; float x0, y0;
    int n = 0;
    while (f >> name >> x0 >> y0) {
        Layer* l = name == "title" ? &g_title : name == "windows" ? &g_windows : name == "rotor_patch" ? &g_rotor
                 : name == "spirit_patch" ? &g_spatch : name == "spirit_L" ? &g_spirit[0] : name == "spirit_M" ? &g_spirit[1]
                 : name == "spirit_R" ? &g_spirit[2] : name == "smoke0" ? &g_smoke[0] : name == "smoke1" ? &g_smoke[1]
                 : name == "smoke2" ? &g_smoke[2] : name == "fog0" ? &g_fog[0] : name == "fog1" ? &g_fog[1] : name == "orbit_patch" ? &g_orbit_patch : name == "john" ? &g_john : nullptr;
        if (l && load(r, d + name + ".png", *l, x0, y0)) n++;
    }
    g_on = n > 0;
    return g_on;
}

void draw(SDL_Renderer* r, float t) {
    if (!g_on) return;
    // the sky first: rotors, then the far hill (observatory, spirits), then the figures
    put(r, g_rotor);
    rotor(r, t, 1487, 101, 118, 19, -0.07f, 5, 3.3f, 3.0f);
    rotor(r, t, 1416, 178, 57, 8, -0.04f, 4, 3.9f, 2.0f);
    windows(r, t);
    spirits(r, t);
    volks(r, t);
    put(r, g_orbit_patch);   // the painted orbit lines give way to the live ones
    orbs(r, t, false);
    ghost_core(r, t);
    orbs(r, t, true);
    smoke(r, t);
    put(r, g_john);          // John stands in front of all of it
    muzzle(r, t);
    title(r, t);
}
}  // namespace fx
