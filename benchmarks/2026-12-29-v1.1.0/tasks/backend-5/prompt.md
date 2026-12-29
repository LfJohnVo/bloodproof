# Numbers about any HTTP app

We want to see how many requests an app gets and how long they take. Add `metered.blood`, namespace
`meter`, with the public layer `Metered`. It provides `http.App` and needs only another `http.App` and
`std.sys.Clock`. It goes around any app, so this works: `provide { Hello.App, Metered } { .. }`.

The app inside works as before, with the same routes and the same answers. `Metered` adds
`GET /metrics`, which answers 200 with content type `text/plain` and text like this:

```
# TYPE http_requests_total counter
http_requests_total{route="/hello/{name}",method="GET",status="200"} 3
http_requests_total{route="/hello/{name}",method="POST",status="202"} 1
http_requests_total{route="none",method="GET",status="404"} 2
# TYPE http_request_ms histogram
http_request_ms_bucket{route="/hello/{name}",le="10"} 2
http_request_ms_bucket{route="/hello/{name}",le="100"} 4
http_request_ms_bucket{route="/hello/{name}",le="1000"} 4
http_request_ms_bucket{route="/hello/{name}",le="+Inf"} 4
http_request_ms_sum{route="/hello/{name}"} 57
http_request_ms_count{route="/hello/{name}"} 4
```

and then the same six lines for the route `none`.

- `http_requests_total` has one line for each route, method and status that occurred, with the number
  of requests. The lines are in the order of route, then method, then status, each from low to high as
  text.
- `route` is the pattern the route was added with, not the path of the request. All requests that fit
  no route or no method of the app count under the route `none`. The number of lines must not grow with
  the paths that strangers try.
- `http_request_ms` has six lines for each route that occurred, in the order of the routes. The time of
  a request is what the app inside takes, in whole milliseconds, rounded down. The `le` lines count the
  requests that took that many milliseconds or less, `sum` adds the times up and `count` is their number.
- Requests for `GET /metrics` are not counted. Before the first other request, the text is only the two
  `# TYPE` lines. Each line ends with a newline.

Leave `package.blood` as it is. `blood check` and `blood test` must succeed.
