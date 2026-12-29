# The cache forgets the wrong things

`cache.blood`, namespace `recent`, keeps the values that were used last. Users report that storing a
new value for a key that is already there sometimes makes another key disappear, and that a cache with
capacity 0 stops the program at the first `put`. We do not trust the rest of it either. Make the module
follow these rules, for every order of calls. The names and signatures of the public functions stay.

- The cache holds at most `capacity` keys, each once.
- `get` and `put` of a key that is there count as a use of it. So does storing a new key. `peek`,
  `len`, `keys` and a `get` that finds nothing do not change anything.
- `put` stores the value. Only when the key is new and the cache is full, the key used longest ago
  goes, and `put` returns it. Otherwise it returns `.None`.
- With capacity 0 nothing is ever stored, and `put` returns `.None`.
- `remove` takes the key out and returns its value, or `.None` when it was not there. The room it
  leaves can be used again.
- `keys` returns the keys that are in the cache, the one used last first. `len` is their number.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
