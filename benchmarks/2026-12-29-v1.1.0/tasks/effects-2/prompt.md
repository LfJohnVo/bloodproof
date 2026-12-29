# Send mail again when the mail server is away

`mailer.blood` defines the service `Mailer`. Add `delivery.blood`, namespace `post`, with two things.

1. A layer that goes around whichever `Mailer` is in use and repeats failed sends:

   ```
   pub layer Mailer.Retry(attempts: u32, wait_ms: i64): Mailer needs { Mailer, std.sys.Clock }
   ```

   - It calls the inner `send` until one succeeds, at most `attempts` times, and returns that receipt.
   - Only `Unavailable` is worth another attempt. `Bounced` goes to the caller at once.
   - It sleeps on the clock between two attempts: `wait_ms` milliseconds after the first one, and
     twice as long as the time before after each further one. It does not sleep when no attempt
     follows.
   - When the last attempt fails too, the caller gets the `Unavailable` of that last attempt.

2. A function that sends one message to many people:

   ```
   pub fn send_all(to: [str], body: str) -> Report needs { Mailer }

   @derive(Eq, Show)
   pub struct Report { pub sent: Vec<u64>, pub bounced: Vec<str>, pub unavailable: Vec<str> }
   ```

   `sent` has the receipts, `bounced` and `unavailable` the addresses that failed for that reason,
   each in the order of `to`. One failure does not stop the others.

Leave the service and `package.blood` as they are. `blood check` and `blood test` must succeed.
