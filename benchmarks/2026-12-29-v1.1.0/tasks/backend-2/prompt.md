# Points that members give to each other

Members of a club give points to each other. `schema.blood` creates the tables in SQLite. Add
`purse.blood`, namespace `purse`, with the queries. Everything runs on the database in scope (`sql.Db`),
and the functions need nothing else:

```
pub struct Taken {}
pub struct NoAccount { pub id: str }
pub struct TooFewPoints { pub points: i64 }
pub struct BadGift {}

@derive(Eq, Show)
pub struct Line { pub move_id: i64, pub other: str, pub points: i64, pub note: str }

pub fn open(id: str, points: i64) needs { sql.Db } fails { Taken, sql.Error }
pub fn points_of(id: str) -> i64 needs { sql.Db } fails { NoAccount, sql.Error }
pub fn give(sender: str, receiver: str, points: i64, note: str) -> i64
    needs { sql.Db } fails { BadGift, NoAccount, TooFewPoints, sql.Error }
pub fn lines(id: str, before: Option<i64>, limit: u64) -> Vec<Line>
    needs { sql.Db } fails { sql.Error }
```

- `open` adds an account with its first points. It fails with `Taken` when the id is in use, and the
  account that has it stays as it is.
- `points_of` returns the points of an account.
- `give` takes the points from the sender, adds them to the receiver, stores one row in `moves` and
  returns the id of that row. Either all of this happens or nothing, also when the database refuses one
  of the statements. Then `give` fails with the `sql.Error`.
- `give` checks in this order. `BadGift`: `points` is not above 0, or sender and receiver are the same.
  `NoAccount`: the sender does not exist, and after that the receiver, with the id that is missing.
  `TooFewPoints`: the sender has less than `points`; it says how many the sender has.
- `lines` returns the moves of an account, the newest first and at most `limit`. With `before`, only
  moves with a lower id than that. `other` is the other account. `points` is negative in the lines of
  the sender. An account that does not exist has no lines.
- Ids and notes are typed in by members and may hold any text.

Leave `schema.blood` and `package.blood` as they are. `blood check` and `blood test` must succeed.
