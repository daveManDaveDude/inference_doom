//! Adapt the frozen Astra kernel to CokieMiner's original race.rs API.
#![allow(unsafe_code, reason = "call the audited x86-64 kernel and read its initialized output")]

use cokieminer_sieve::SieveSize;
use std::mem::MaybeUninit;

#[repr(C, align(64))]
struct Block([u8; 64]);

const WORK_BLOCKS: usize = (17_024 + 4 * 768) / 64;

// Same ABI on Windows and Linux. The compiler handles the Windows call boundary.
unsafe extern "sysv64" {
    fn sieve(out: *mut u8, limit: u32, bytes: usize, work: *mut u8);
}

pub fn check_cpu() {
    assert!(is_x86_feature_detected!("avx512bw")
        && is_x86_feature_detected!("avx512f")
        && is_x86_feature_detected!("avx2")
        && is_x86_feature_detected!("bmi1")
        && is_x86_feature_detected!("bmi2"), "Astra requires AVX-512F/BW, AVX2 and BMI1/2");
}

pub struct PrimeSieve {
    size: SieveSize,
    storage: Vec<Block>,
}

impl PrimeSieve {
    pub fn new(size: SieveSize) -> Self {
        let limit = size.limit();
        assert!((5..=10_000_000).contains(&limit));
        let bytes = size.bytes() + 1; // Astra writes floor(limit/30) + 2
        let mut storage = Vec::<Block>::with_capacity(bytes.div_ceil(64));
        let mut work = MaybeUninit::<[Block; WORK_BLOCKS]>::uninit();
        // SAFETY: check_cpu runs before any workers start. Both allocations are
        // aligned, disjoint and private. The kernel rebuilds its scratch each
        // pass and writes the output prefix. Padding stays untyped and unread.
        unsafe {
            sieve(storage.as_mut_ptr().cast(), limit as u32, bytes, work.as_mut_ptr().cast());
        }
        Self { size, storage }
    }

    pub fn is_prime(&self, n: usize) -> bool {
        const MASKS: [u8; 30] = [
            0, 1, 0, 0, 0, 0, 0, 2, 0, 0, 0, 4, 0, 8, 0,
            0, 0, 16, 0, 32, 0, 0, 0, 64, 0, 0, 0, 0, 0, 128,
        ];
        if n < 2 || n > self.size.limit() { return false; }
        if matches!(n, 2 | 3 | 5) { return true; }
        let mask = MASKS[n % 30];
        // SAFETY: n/30 indexes only the initialized prefix from sieve().
        let byte = unsafe { *self.storage.as_ptr().cast::<u8>().add(n / 30) };
        mask != 0 && byte & mask == 0
    }

    pub fn count_primes(&self) -> usize {
        (2..=self.size.limit()).filter(|&n| self.is_prime(n)).count()
    }
}
