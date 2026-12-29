# Put the reading list on HTTP

`books.blood`, namespace `shelf`, has a reading list: the service `Shelf` and its layer `Shelf.Memory`.
Give it an HTTP interface. The public layer `Shelf.Http.App` provides `http.App` and needs only `Shelf`,
so `provide { Shelf.Memory, Shelf.Http.App } { http.call(.Get, "/books") }` works.

| Request | Answer |
|---|---|
| `GET /books` | 200 and a JSON array with all books, in the order of `Shelf.list` |
| `GET /books?read=true`, `GET /books?read=false` | the same, only the books in that state; 400 for any other value of `read` |
| `POST /books` with `{"title": "Dune", "year": 1965}` | 201 and the new book |
| `GET /books/{id}` | 200 and the book |
| `POST /books/{id}/finish` | marks the book as read, 204 and no body |
| `DELETE /books/{id}` | takes the book off the list, 204 and no body |

A book in JSON is `{"id": 1, "title": "Dune", "year": 1965, "read": false}`.

- An id that is not on the list, or is not a number, gets 404. So does any other path.
- A book that `Shelf.add` refuses, and a body that is not JSON of that form, get 422. Nothing is added.
- Another method on one of these paths gets 405, with the methods that do exist in the header `Allow`.

You may add to `books.blood`, but what is there keeps its name, its signature and its behaviour. Leave
`package.blood` as it is. `blood check` and `blood test` must succeed.
