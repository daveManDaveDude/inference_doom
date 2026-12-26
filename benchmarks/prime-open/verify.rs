//! Cross-check every flag, including boundary sizes, outside of timing.
use cokieminer_sieve::{PrimeSieve, SieveSize};
mod astra;

fn main() {
    astra::check_cpu();
    let largest: usize = 10_000_000;
    let mut reference = vec![true; largest + 1];
    reference[0] = false;
    reference[1] = false;
    for p in 2..=largest.isqrt() {
        if reference[p] {
            for n in (p * p..=largest).step_by(p) {
                reference[n] = false;
            }
        }
    }
    let limits = (5..=512).chain([
        997, 1_000, 28_089, 28_090, 100_000, 299_999, 300_000, 300_001,
        510_509, 510_510, 510_511, 999_999, 1_000_000, 1_000_001, largest,
    ]);
    for limit in limits {
        let size = SieveSize::new(limit).unwrap();
        let rust = PrimeSieve::new(size);
        let astra = astra::PrimeSieve::new(size);
        let mut count = 0;
        let mut sum = 0u64;
        let mut last = 0;
        for (n, &prime) in reference[..=limit].iter().enumerate() {
            assert_eq!(prime, rust.is_prime(n), "Rust, limit {limit}, n={n}");
            assert_eq!(prime, astra.is_prime(n), "Astra, limit {limit}, n={n}");
            if prime {
                count += 1;
                sum += n as u64;
                last = n;
            }
        }
        assert_eq!(count, rust.count_primes());
        assert_eq!(count, astra.count_primes());
        if limit == 1_000_000 {
            assert_eq!((count, sum, last), (78_498, 37_550_402_023, 999_983));
            println!("limit={limit} count={count} sum={sum} last={last}");
        }
    }
    println!("Both sieves agree with Eratosthenes at every integer for 523 limits.");
}
