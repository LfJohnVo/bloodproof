# A strict frame format for messages

Devices sign the bytes of a message, so one message must have exactly one encoding. Add
`frame.blood`, namespace `wire`:

```
@derive(Eq, Show)
pub struct Message { pub id: u64, pub topic: str, pub labels: Vec<str>, pub urgent: bool }

pub struct BadFrame {}

pub fn encode(m: Message) -> Vec<u8>
pub fn decode(bytes: [u8]) -> Message fails { BadFrame }
```

A frame is the byte 0x42, then a number that says how many bytes follow, then the fields.

- A number is written in groups of 7 bits, the lowest group first, one byte per group. The top bit of
  a byte is set when another byte follows. A number takes as few bytes as possible: 0 is `00`, 127 is
  `7f`, 128 is `80 01`. The largest is the largest `u64`.
- A field is one byte with its kind, then a number with the size of its content in bytes, then the
  content.
- The kinds, in the order in which they appear: 1 is the id, whose content is a number, and 2 is the
  topic, in UTF-8. Both are always there, once. 3 is a label, in UTF-8, once per label in the order of
  `labels`. 4 is there, with no content, only when the message is urgent.

For example, id 300, topic `hi`, one label `a`, urgent, is
`42 0d 01 02 ac 02 02 02 68 69 03 01 61 04 00`.

`decode` returns the message for a frame that `encode` can produce. For all other bytes it fails with
`BadFrame`: frames cut short, bytes after the end, a number written longer than needed or above `u64`,
an unknown kind, fields missing, repeated or out of order, text that is not UTF-8, and so on. The bytes
come from the network. No input may stop the program.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
