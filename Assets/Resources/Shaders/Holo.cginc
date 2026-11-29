// The diorama's build animation (Cor, 2026-11-29: "each item and wall a small animation, like starting as a blue
// dithered hologram, appearing bottom up and then shifting to the color it's supposed to be"), shared by
// PropHunt/Diorama (the table's ground and walls) and PropHunt/LitHolo (its props while they appear).
// A piece is born at a time (seconds, PHMiniMap's clock: _UdonPHHoloNow is set every frame while the table builds):
// from then it rises from its foot at HOLO_RISE metres a second as a blue screen of dots with a bright edge on top,
// then, once risen, fills in and turns to its own colour over HOLO_TINT seconds.
#ifndef PROPHUNT_HOLO_INCLUDED
#define PROPHUNT_HOLO_INCLUDED

float _UdonPHHoloNow;

#define HOLO_RISE 3.2
#define HOLO_TINT 0.8
#define HOLO_TOP 2.9      // (a storey's walls are up after HOLO_TOP / HOLO_RISE seconds)

// an ordered 4x4 dither threshold for the pixel at p (screen pixels), 0..1
float HoloBayer(float2 p)
{
    int x = (int)p.x, y = (int)p.y;
    int a = ((x ^ y) & 1) * 2 + (y & 1);
    int b = (((x >> 1) ^ (y >> 1)) & 1) * 2 + ((y >> 1) & 1);
    return (a * 4 + b + 0.5) / 16.0;
}

// h: the pixel's height over the piece's foot (metres), born: the piece's birth, pix: the screen pixel, col: its own
// colour. Returns the colour to draw; discards what is not there yet.
float3 Holo(float h, float born, float2 pix, float3 col)
{
    float t = _UdonPHHoloNow - born;
    if (t > HOLO_TOP / HOLO_RISE + HOLO_TINT) return col;   // (built: the usual colour, nothing else)
    float top = t * HOLO_RISE;
    clip(top - h);
    float k = saturate((t - HOLO_TOP / HOLO_RISE) / HOLO_TINT);   // 0 the hologram .. 1 its own colour
    // the dots fill in as it turns
    clip(lerp(0.62, 1.02, k) - HoloBayer(pix));
    float edge = saturate(1.0 - (top - h) / 0.3) * (1.0 - k);   // a bright line where it is rising
    float3 holo = float3(0.02, 0.16, 1.0) * (1.0 + 1.8 * edge);
    return lerp(holo, col, k * k);
}

#endif
