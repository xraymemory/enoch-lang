// The same fixed-point grid and escape test as mandelbrot.en.
fn escape(cx: i64, cy: i64, limit: i64) -> i64 {
    let (mut x, mut y) = (0_i64, 0_i64);
    for k in 0..limit {
        let xx = x * x;
        let yy = y * y;
        if xx + yy > 17179869184 {
            return k;
        }
        y = ((x * y) >> 15) + cy;
        x = ((xx - yy) >> 16) + cx;
    }
    limit
}

fn row(side: i64, cy: i64, limit: i64) -> i64 {
    (0..side)
        .map(|i| escape(i * 196608 / side - 131072, cy, limit))
        .sum()
}

fn image(side: i64, limit: i64) -> i64 {
    (0..side)
        .map(|j| row(side, j * 196608 / side - 98304, limit))
        .sum()
}

fn main() {
    let mut args = std::env::args().skip(1);
    let side = args.next().and_then(|s| s.parse().ok()).unwrap_or(768);
    let limit = args.next().and_then(|s| s.parse().ok()).unwrap_or(384);
    if !(1..=65536).contains(&side) || !(1..=1000000).contains(&limit) {
        println!("-1");
        return;
    }
    println!("{}", image(side, limit));
}
