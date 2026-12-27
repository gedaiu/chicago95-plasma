#define _GNU_SOURCE
#include <dlfcn.h>
#include <link.h>
#include <stdlib.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_BITMAP_H
#include FT_OUTLINE_H

/* Windows 7 takes six on/off samples across a pixel and none down it; each colour averages the six around its third. */
enum { SAMPLES = 6, SAMPLES_PER_COLOUR = 2, LARGEST_FITTED_PPEM = 20 };
static const unsigned char INK[SAMPLES + 1] = {0, 36, 73, 111, 153, 197, 255};

#define FREETYPE_FUNCTIONS(EACH)                                                                                  \
  EACH(FT_Load_Glyph) EACH(FT_Render_Glyph) EACH(FT_GlyphSlot_Own_Bitmap) EACH(FT_Outline_New)                    \
  EACH(FT_Outline_Copy) EACH(FT_Outline_Done) EACH(FT_Outline_Get_CBox) EACH(FT_Outline_Translate)                \
  EACH(FT_Outline_Transform) EACH(FT_Outline_Get_Bitmap)

struct freetype {
  const void *caller;
#define MEMBER(name) __typeof__(&name) name;
  FREETYPE_FUNCTIONS(MEMBER)
};

static void *find_function(void *library, const char *name) {
  void *found = library ? dlsym(library, name) : NULL;
  return found ? found : dlsym(RTLD_NEXT, name);
}

/* A program can hold several FreeTypes, some loaded privately: a face only works with the one its caller links to. */
static int find_freetype(struct freetype *freetype, const void *caller) {
  if (freetype->caller == caller) return 1;
  Dl_info info;
  struct link_map *map = NULL;
  int known = dladdr1(caller, &info, (void **)&map, RTLD_DL_LINKMAP) && map && *map->l_name;
  void *library = known ? dlopen(map->l_name, RTLD_LAZY | RTLD_NOLOAD) : NULL;
  int complete = 1;
#define FIND(name) complete &= (freetype->name = find_function(library, #name)) != NULL;
  FREETYPE_FUNCTIONS(FIND)
  if (library) dlclose(library);
  freetype->caller = complete ? caller : NULL;
  return complete;
}

static void average_samples(const unsigned char *samples, int samples_pitch, FT_Bitmap *bitmap) {
  int across = (int)bitmap->width * SAMPLES_PER_COLOUR;
  for (int row = 0; row < (int)bitmap->rows; row++)
    for (int colour = 0; colour < (int)bitmap->width; colour++) {
      int ink = 0;
      for (int offset = -SAMPLES_PER_COLOUR; offset < SAMPLES - SAMPLES_PER_COLOUR; offset++) {
        int at = colour * SAMPLES_PER_COLOUR + offset;
        if (at >= 0 && at < across) ink += samples[row * samples_pitch + at / 8] >> (7 - at % 8) & 1;
      }
      bitmap->buffer[row * bitmap->pitch + colour] = INK[ink];
    }
}

static FT_Error render_colours(const struct freetype *freetype, FT_GlyphSlot slot) {
  FT_Outline wide;
  FT_Error error = freetype->FT_Outline_New(slot->library, slot->outline.n_points, slot->outline.n_contours, &wide);
  if (error) return error;
  FT_BBox box;
  freetype->FT_Outline_Copy(&slot->outline, &wide);
  freetype->FT_Outline_Get_CBox(&wide, &box);
  /* A colour reads samples from the pixel beside its own. */
  int left = (int)(box.xMin >> 6) - 1, right = (int)((box.xMax + 63) >> 6) + 1;
  int bottom = (int)(box.yMin >> 6), top = (int)((box.yMax + 63) >> 6);
  FT_Matrix widen = {SAMPLES * 0x10000L, 0, 0, 0x10000L};
  freetype->FT_Outline_Translate(&wide, -left * 64L, -bottom * 64L);
  freetype->FT_Outline_Transform(&wide, &widen);

  FT_Bitmap samples = {.rows = top - bottom, .width = (right - left) * SAMPLES, .pixel_mode = FT_PIXEL_MODE_MONO};
  FT_Bitmap colours = {.rows = top - bottom, .width = (right - left) * 3, .pixel_mode = FT_PIXEL_MODE_LCD, .num_grays = 256};
  samples.pitch = (int)(samples.width + 7) / 8;
  colours.pitch = (int)(colours.width + 3) & ~3;
  samples.buffer = calloc(samples.rows + 1, samples.pitch);
  colours.buffer = calloc(colours.rows + 1, colours.pitch);
  error = samples.buffer && colours.buffer ? freetype->FT_Outline_Get_Bitmap(slot->library, &wide, &samples)
                                           : FT_Err_Out_Of_Memory;
  if (!error) {
    average_samples(samples.buffer, samples.pitch, &colours);
    FT_Bitmap outline_bitmap = slot->bitmap;
    slot->bitmap = colours;
    slot->format = FT_GLYPH_FORMAT_BITMAP;
    error = freetype->FT_GlyphSlot_Own_Bitmap(slot);
    if (error) {
      slot->bitmap = outline_bitmap;
      slot->format = FT_GLYPH_FORMAT_OUTLINE;
    } else {
      slot->bitmap_left = left;
      slot->bitmap_top = top;
    }
  }
  free(samples.buffer);
  free(colours.buffer);
  freetype->FT_Outline_Done(slot->library, &wide);
  return error;
}

static FT_Error render_glyph(const struct freetype *freetype, FT_GlyphSlot slot, FT_Render_Mode mode) {
  int coloured = mode == FT_RENDER_MODE_LCD && slot->format == FT_GLYPH_FORMAT_OUTLINE && slot->outline.n_points > 0;
  if (coloured && !render_colours(freetype, slot)) return 0;
  return freetype->FT_Render_Glyph(slot, mode);
}

static int keeps_its_own_widths(FT_Face face, FT_Int32 flags) {
  return FT_LOAD_TARGET_MODE(flags) == FT_RENDER_MODE_MONO || (flags & (FT_LOAD_NO_SCALE | FT_LOAD_NO_HINTING)) ||
         !FT_IS_SCALABLE(face) || FT_HAS_COLOR(face) || !face->size ||
         face->size->metrics.y_ppem > LARGEST_FITTED_PPEM;
}

FT_Error FT_Render_Glyph(FT_GlyphSlot slot, FT_Render_Mode mode) {
  static _Thread_local struct freetype freetype;
  if (!find_freetype(&freetype, __builtin_return_address(0))) return FT_Err_Unimplemented_Feature;
  return render_glyph(&freetype, slot, mode);
}

/* Windows spaces letters by their black-and-white widths, whatever the smoothing. */
FT_Error FT_Load_Glyph(FT_Face face, FT_UInt glyph, FT_Int32 flags) {
  static _Thread_local struct freetype freetype;
  if (!find_freetype(&freetype, __builtin_return_address(0))) return FT_Err_Unimplemented_Feature;
  if (keeps_its_own_widths(face, flags)) return freetype.FT_Load_Glyph(face, glyph, flags);

  FT_Int32 outline = flags & ~(FT_LOAD_TARGET_(15) | FT_LOAD_FORCE_AUTOHINT | FT_LOAD_RENDER);
  if (freetype.FT_Load_Glyph(face, glyph, outline | FT_LOAD_TARGET_MONO)) return freetype.FT_Load_Glyph(face, glyph, flags);
  FT_Pos advance = face->glyph->advance.x, metrics_advance = face->glyph->metrics.horiAdvance;
  FT_Error error = freetype.FT_Load_Glyph(face, glyph, outline | FT_LOAD_TARGET_LCD);
  if (error) return error;
  face->glyph->advance.x = advance;
  face->glyph->metrics.horiAdvance = metrics_advance;
  face->glyph->lsb_delta = face->glyph->rsb_delta = 0;
  return flags & FT_LOAD_RENDER ? render_glyph(&freetype, face->glyph, FT_LOAD_TARGET_MODE(flags)) : 0;
}
