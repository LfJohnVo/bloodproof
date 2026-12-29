# A check that tells good run-length codecs from bad ones

We receive implementations of the same run-length format from several teams and want one function that
accepts the right ones and turns down the wrong ones. Add `laws.blood`, namespace `rle`:

```
pub fn codec_ok(encode: |[u8]| -> Vec<u8>, decode: |[u8]| -> Option<Vec<u8>>, seed: u64) -> bool
```

The format:

- The encoded form is a list of pairs of bytes: a count from 1 to 255, then the byte that is repeated.
- The encoder uses as few pairs as possible. A run longer than 255 is written as pairs with count 255
  followed by one pair with the rest. An empty input encodes to an empty output.
- Decoding the encoded form of any input gives that input back.
- The decoder accepts every list of pairs with counts from 1 to 255, also one that uses more pairs than
  needed. It returns `.None` for an input of odd length and for one with a count of 0 anywhere.

`codec_ok` makes up its own inputs from `seed` and calls the two functions with them.

- It returns `true` for a codec that follows the format, whatever the seed.
- It returns `false` for a codec that breaks any of the rules above, whatever the seed. The faults we
  have seen show on inputs of at most 600 bytes, some of them only on particular kinds of input.
- The same seed always gives the same result, and one call takes less than a second.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
