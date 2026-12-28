// A one-reply-per-input actor engine, specialized to the same ring as actors.en.
use std::sync::mpsc::sync_channel;
use std::thread;

#[derive(Clone, Copy)]
struct Mail {
    to: usize,
    from: i64,
    tag: i64,
    value: i64,
}

fn receive(state: &mut i64, mail: &mut Mail, n: usize) {
    let me = mail.to;
    let steps = if mail.tag > 0 {
        mail.tag - 1
    } else {
        -1 - mail.tag
    };
    let mut x = state
        .wrapping_mul(31)
        .wrapping_add(mail.value)
        .wrapping_add(mail.from)
        .wrapping_add(mail.tag);
    for _ in 0..steps {
        x = x.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
        x ^= x >> 21;
    }
    *state = x;
    mail.to = if mail.tag > 0 {
        if me + 1 == n {
            0
        } else {
            me + 1
        }
    } else if me == 0 {
        n - 1
    } else {
        me - 1
    };
    mail.from = me as i64;
    mail.value = x.wrapping_add(me as i64);
}

// Keep the original queue index so replies merge in deterministic order.
type Batch = Vec<(usize, Mail)>;

fn drain(batch: &mut Batch, states: &mut [i64], start: usize, n: usize) {
    for (_, mail) in batch {
        receive(&mut states[mail.to - start], mail, n);
    }
}

fn run(states: &mut [i64], queue: &mut [Mail], rounds: i64, workers: usize) -> usize {
    let n = states.len();
    let mut delivered = 0;
    if workers == 1 {
        // Reading each slot once, we can replace it with its sole reply in place.
        for _ in 0..rounds {
            for mail in &mut *queue {
                receive(&mut states[mail.to], mail, n);
            }
            delivered += queue.len();
        }
        return delivered;
    }

    thread::scope(|scope| {
        // A single owner per disjoint state slice, with the caller as lane zero.
        // Two channel transfers per remote lane per epoch, not per message.
        let split = |i: usize| (i * n).div_ceil(workers);
        let (local, mut rest) = states.split_at_mut(split(1));
        let mut pool = Vec::new();
        let mut batches: Vec<Batch> = (0..workers)
            .map(|_| Vec::with_capacity(2 * split(1)))
            .collect();
        for lane in 1..workers {
            let start = split(lane);
            let (owned, tail) = rest.split_at_mut(split(lane + 1) - start);
            rest = tail;
            let (send, jobs) = sync_channel::<Batch>(1);
            let (done, recv) = sync_channel(1);
            pool.push((send, recv));
            scope.spawn(move || {
                for mut batch in jobs {
                    drain(&mut batch, owned, start, n);
                    done.send(batch).unwrap();
                }
            });
        }
        for round in 0..rounds {
            for (index, &mail) in queue.iter().enumerate() {
                batches[mail.to * workers / n].push((index, mail));
            }
            for ((send, _), batch) in pool.iter().zip(&mut batches[1..]) {
                send.send(std::mem::take(batch)).unwrap();
            }
            drain(&mut batches[0], local, 0, n);
            for ((_, recv), batch) in pool.iter().zip(&mut batches[1..]) {
                *batch = recv.recv().unwrap();
            }
            delivered += queue.len();
            // Like the Enoch runtime, don't route a final, never-consumed batch.
            if round + 1 < rounds {
                for batch in &mut batches {
                    for (index, reply) in batch.drain(..) {
                        queue[index] = reply;
                    }
                }
            }
        }
    });
    delivered
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mut arg = |default: i64| args.next().and_then(|s| s.parse().ok()).unwrap_or(default);
    let n = arg(2048);
    let rounds = arg(32);
    let workers = arg(1);
    let work = arg(1024);
    if !(1..=524288).contains(&n)
        || !(1..=1000000).contains(&rounds)
        || !(1..=64).contains(&workers)
        || !(0..=1000000).contains(&work)
    {
        println!("-1");
        return;
    }
    let mut states: Vec<_> = (0..n).collect();
    let mut queue = Vec::with_capacity(2 * states.len());
    for to in 0..states.len() {
        queue.push(Mail {
            to,
            from: -1,
            tag: work + 1,
            value: to as i64 + 17,
        });
    }
    for to in 0..states.len() {
        queue.push(Mail {
            to,
            from: -1,
            tag: -1 - work,
            value: to as i64 + 71,
        });
    }
    let delivered = run(&mut states, &mut queue, rounds, workers as usize);
    let checksum = states
        .iter()
        .fold(0_i64, |h, &x| h.wrapping_mul(1315423911).wrapping_add(x));
    // Each turn sends exactly one message. No drops or restarts, nonempty
    // queue at the round limit (status 2); same report order as actors.en.
    println!("2");
    println!("{workers}");
    println!("{rounds}");
    println!("{delivered}");
    println!("{delivered}");
    println!("0");
    println!("0");
    println!("{}", queue.len());
    println!("{}", states.len());
    println!("{checksum}");
    if n <= 16 {
        for state in states {
            println!("{state}");
        }
    }
}
