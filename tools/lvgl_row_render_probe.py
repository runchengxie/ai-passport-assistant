"""Compile pinned LVGL code, with only candidate source-load expressions adapted.

No vendor files are modified. Generated source/binary/report belong outside Git.
The reference compiles original LVGL sampling and integer coordinate mapping;
only the candidate replaces planar pointer loads by a two-row stream sampler.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time


def function(source, signature):
    start = source.index(signature)
    brace = source.index('{', start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]


def generate(vendor):
    transform = (vendor / 'src/draw/sw/lv_draw_sw_transform.c').read_text()
    color = (vendor / 'src/misc/lv_color.c').read_text()
    # The first occurrence is a declaration: start at the implementation region.
    sample = function(transform[transform.index('#if LV_DRAW_SW_SUPPORT_RGB565A8\n\nstatic'):],
                      'static void transform_rgb565a8(')
    candidate = sample.replace('transform_rgb565a8(', 'sample_rows(')
    replacements = {
        'const lv_opa_t * src_alpha = src + src_stride * src_h;': '',
        'const uint16_t * src_tmp_u16 = (const uint16_t *)(src + (ys_int * src_stride) + xs_int * 2);': '',
        'src_tmp_u16[0]': 'cache->Color(xs_int, ys_int)',
        'src_tmp_u16[x_next]': 'cache->Color(xs_int + x_next, ys_int)',
        '*(const uint16_t *)((uint8_t *)src_tmp_u16 + (y_next * src_stride))': 'cache->Color(xs_int, ys_int + y_next)',
        'const lv_opa_t * src_alpha_tmp = src_alpha;': '',
        'src_alpha_tmp += (ys_int * alpha_stride) + xs_int;': '',
        'src_alpha_tmp[0]': 'cache->Alpha(xs_int, ys_int)',
        'src_alpha_tmp[x_next]': 'cache->Alpha(xs_int + x_next, ys_int)',
        'src_alpha_tmp[y_next * alpha_stride]': 'cache->Alpha(xs_int, ys_int + y_next)',
        'int32_t alpha_stride = src_stride / 2;': '(void) src; (void) src_stride;',
    }
    for old, new in replacements.items():
        if old not in candidate:
            raise ValueError(f'pinned LVGL expression missing: {old}')
        candidate = candidate.replace(old, new)
    point = function(transform[transform.rindex('static void transform_point_upscaled'):],
                     'static void transform_point_upscaled')
    mix = function(color, 'uint16_t LV_ATTRIBUTE_FAST_MEM lv_color_16_16_mix').replace('LV_ATTRIBUTE_FAST_MEM ', '')
    blend_source = (vendor / 'src/draw/sw/blend/lv_draw_sw_blend_to_rgb565.c').read_text()
    blend = function(blend_source[blend_source.index('static void LV_ATTRIBUTE_FAST_MEM rgb565_image_blend('):], 'else if(mask_buf && opa >= LV_OPA_MAX)')
    blend = 'void Blend(const uint16_t* src_buf_u16, uint16_t* dest_buf_u16, const uint8_t* mask_buf, int w) ' + blend[blend.index('{'):]
    blend = blend.replace('{', '{ int x,y,h=1,dest_stride=w*2,src_stride=w*2,mask_stride=w;', 1)
    typedef = transform[transform.index('typedef struct {'):transform.index('} point_transform_dsc_t;') + len('} point_transform_dsc_t;')]
    # Execute the actual pinned scale-only mapping and per-row setup. Rotation is
    # deliberately excluded; a two-row cache cannot handle arbitrary rotation.
    mapping = transform[transform.index('    /*If scaled only'):transform.index('        switch(src_cf)')]
    return '\n'.join([typedef, point, mix, blend, sample, candidate,
        'void Render(const lv_area_t* dest_area, const Draw* draw_dsc, const uint8_t* src, bool bounded, uint16_t* output) {',
        'point_transform_dsc_t tr_dsc{}; tr_dsc.scale_x=draw_dsc->scale_x; tr_dsc.scale_y=draw_dsc->scale_y; tr_dsc.pivot=draw_dsc->pivot; tr_dsc.pivot_x_256=tr_dsc.pivot.x*256; tr_dsc.pivot_y_256=tr_dsc.pivot.y*256;',
        'int src_w=96,src_h=112,dest_w=dest_area->x2-dest_area->x1+1,dest_h=dest_area->y2-dest_area->y1+1; bool is_rotated=false; int32_t xs_ups=0,ys_ups=0,ys_ups_start=0,ys_step_256_original=0,xs_step_256=0,ys_step_256=0;',
        mapping,
        'uint16_t c[144]{}; uint8_t a[144]{}; if(bounded) sample_rows(src,96,112,192,xs_ups,ys_ups,xs_step_256,ys_step_256,dest_w,c,a,true,true); else transform_rgb565a8(src,96,112,192,xs_ups,ys_ups,xs_step_256,ys_step_256,dest_w,c,a,true,true);',
        'if(bounded) { Require(!cache->Failed()); } for(int x=0;x<dest_w;++x) { uint16_t bg=uint16_t((x+dest_area->x1)*173+(y+dest_area->y1)*379); output[y*dest_w+x]=bg; } Blend(c,output+y*dest_w,a,dest_w);',
        '} }'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lvgl', type=Path, required=True)
    parser.add_argument('--pack', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    repo = Path(__file__).resolve().parents[1]
    template = Path(__file__).with_suffix('.cc').read_text()
    source = template.replace('// PINNED_LVGL_CODE', generate(args.lvgl))
    generated = args.output_dir / 'probe.generated.cc'
    generated.write_text(source)
    binary = args.output_dir / 'probe'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-I', str(repo / 'firmware/main/local_terminal'), str(generated), '-o', str(binary)], check=True)
    started = time.perf_counter()
    result = subprocess.run([str(binary), str(args.pack)], check=True, text=True, capture_output=True)
    report = json.loads(result.stdout)
    report.update(matrix={'scale': 384, 'rotation': 0, 'pivots': [[0, 0], [48, 56], [17, 39]],
                          'clip_insets': [0, 1, 13], 'chunk_heights': [1, 4, 7, 168],
                          'background': 'global-coordinate RGB565 gradient'},
                  excluded_workspace='Host reference planar frame and output vectors; FILE internals; call stack; LVGL allocator/strip/display buffers. Existing four-line144-wide RGB565A8 strip would add1728 bytes. No target sizeof claim.',
                  lvgl_blend_sha256=hashlib.sha256((args.lvgl / 'src/draw/sw/blend/lv_draw_sw_blend_to_rgb565.c').read_bytes()).hexdigest(),
                  lvgl_color_sha256=hashlib.sha256((args.lvgl / 'src/misc/lv_color.c').read_bytes()).hexdigest(),
                  generated_source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                  helper_source_sha256={name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
                                        for name in ('firmware/main/local_terminal/frame_rle.h',
                                                     'firmware/main/local_terminal/frame_rle_stream.h',
                                                     'firmware/main/local_terminal/frame_sample_cache.h',
                                                     'tools/lvgl_row_render_probe.cc',
                                                     'tools/lvgl_row_render_probe.py')},
                  host_seconds=time.perf_counter() - started, pack_sha256=hashlib.sha256(args.pack.read_bytes()).hexdigest(),
                  lvgl_transform_sha256=hashlib.sha256((args.lvgl / 'src/draw/sw/lv_draw_sw_transform.c').read_bytes()).hexdigest(),
                  scope='Host scale384 zero-rotation pinned transform and RGB565 normal full-opacity composition; excludes LVGL display/allocator integration, target stack/CPU and hardware acceptance.')
    (args.output_dir / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
