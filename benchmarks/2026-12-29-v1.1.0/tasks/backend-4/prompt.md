# Exchange rates before the client gives up

`bank.blood`, namespace `rates`, has the service `Bank`. It is slow, it breaks down, and our clients do
not wait forever. Add `gateway.blood` with the public layer `Gateway.App`, which provides `http.App` and
needs only `Bank`, `std.sys.Clock` and `std.tasks.Tasks`.

`GET /rates/{currency}` asks the bank and answers 200 with JSON like `{"currency": "EUR", "rate": 108}`.
Other paths get 404.

The time:

- The client says in the header `X-Timeout-Ms` how many milliseconds it waits, from 1 to 10000. Without
  the header it is 2000. Any other value gets 400, and the bank is not called.
- That time covers the whole request, with all calls to the bank and all waits between them. When it is
  over, the request gets 504 at that moment, also when the bank is still busy with a call.

When the bank fails:

- `Unknown`: 404 at once.
- `Down`: wait and call again. The wait is 100 ms after the first failed call, 200 ms after the second
  and 400 ms after the third.
- `Busy`: the same, but the wait is the `wait_ms` that the bank asks for.
- A request makes at most four calls. When the fourth fails with `Down` or `Busy`, it gets 503 at once.
- When a wait would not be over before the client's time is, the request gets 504 at once and does
  not wait.

Leave `bank.blood` and `package.blood` as they are. `blood check` and `blood test` must succeed.
