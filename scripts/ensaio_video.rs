#[path = "../clients/windows/src/frame.rs"]
mod frame;
use frame::{downscale, Bgra};
use std::hint::black_box;
use std::time::Instant;

fn half(src: Bgra) -> Bgra {
    let (w, h) = (src.width / 2, src.height / 2);
    assert!(w > 0 && h > 0 && w * 2 == src.width && h * 2 == src.height);
    let pitch = 4 * src.width as usize;
    let mut pixels = vec![0; 4 * w as usize * h as usize];
    for (row, dst) in src
        .data
        .chunks_exact(2 * pitch)
        .zip(pixels.chunks_exact_mut(pitch / 2))
    {
        let (top, bot) = row.split_at(pitch);
        for ((a, b), d) in top
            .chunks_exact(8)
            .zip(bot.chunks_exact(8))
            .zip(dst.chunks_exact_mut(4))
        {
            for c in 0..4 {
                d[c] = ((a[c] as u16 + b[c] as u16 + a[c + 4] as u16 + b[c + 4] as u16) >> 2) as u8;
            }
        }
    }
    Bgra {
        width: w,
        height: h,
        data: pixels,
    }
}
fn measure(img: &Bgra, opt: bool) -> (Bgra, f64) {
    let copy = black_box(img.clone());
    let start = Instant::now();
    let out = black_box(if opt {
        half(copy)
    } else {
        downscale(copy, img.width / 2)
    });
    (out, start.elapsed().as_secs_f64() * 1000.)
}
fn main() {
    for (w, h) in [(2, 2), (38, 14), (3840, 2160)] {
        let mut g = 113u32;
        let data = (0..w * h * 4)
            .map(|_| {
                g = g.wrapping_mul(1664525).wrapping_add(1013904223);
                (g >> 24) as u8
            })
            .collect();
        let img = Bgra {
            width: w,
            height: h,
            data,
        };
        let mut orig = Vec::new();
        let mut trial = Vec::new();
        for i in 0..32 {
            let (a, t) = measure(&img, i % 2 == 0);
            let (b, u) = measure(&img, i % 2 != 0);
            assert!(a == b);
            if i >= 2 {
                let (x, y) = if i % 2 == 0 { (u, t) } else { (t, u) };
                orig.push(x);
                trial.push(y);
            }
        }
        orig.sort_by(f64::total_cmp);
        trial.sort_by(f64::total_cmp);
        for (kind, v) in [("base", &orig), ("half", &trial)] {
            println!(
                "{}x{} {} n={} p50_ms={:.4} p95_ms={:.4} identical=true",
                w,
                h,
                kind,
                v.len(),
                (v[14] + v[15]) / 2.,
                v[28]
            );
        }
    }
}
