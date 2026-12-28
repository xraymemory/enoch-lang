fn mix(n:i64,seed:i64)->i64 {
    let mut x=seed;
    for _ in 0..n {
        x=(x*1664525+1013904223)&2147483647;
        x=x^(x>>11);
    }
    x
}
fn main(){
    let n=std::env::args().nth(1).and_then(|s|s.parse().ok()).unwrap_or(60000000);
    println!("{}",mix(n,12345));
}
