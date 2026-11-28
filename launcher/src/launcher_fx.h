// Living art for the launcher's background picture (assets/fx; skin.ini fx=1).
#pragma once
#include <SDL.h>
#include <string>

namespace fx {
// Loads the effect layers for a background `bw` x `bh` shown over a `win_w` x `win_h`
// logical window. False (and nothing drawn) if the layers are missing.
bool init(SDL_Renderer* r, const std::string& assets_dir, SDL_Texture* bg, int bw, int bh, int win_w, int win_h);
// Draws the effects over the background for time `t` seconds.
void draw(SDL_Renderer* r, float t);
}  // namespace fx
