# Outbox contract

Status: planned.

## Delivery (planned)

`flush` delivers queued messages through a courier.

| ID | Guarantee |
|---|---|
| G1 | Messages for one recipient are delivered in the order they were put. |
| G2 | A message the server doesn't acknowledge stays queued, and the next flush sends it again. |
| G3 | An acknowledged message is never sent again. |
| G4 | A busy recipient can't hold back the others: a flush takes one message per recipient in turn. |
| G5 | A flush stops when its time budget is used up, and leaves the rest queued. |
| G6 | A message the server refuses is parked, and later messages for that recipient still go. |
| G7 | Messages still queued when a process exits are delivered by the next one that opens the file. |
| G8 | A server that doesn't answer within the timeout counts as not acknowledging. |
| G9 | A connection the server drops is reopened within the same flush. |
| G10 | One connection carries many messages. |
| G11 | A server that can't be reached counts as not acknowledging. |
| G12 | A recipient whose messages aren't acknowledged doesn't stop the others in the same flush. |

## Receipts (planned)

`receipts(since)` will list the acknowledged messages with the time of each acknowledgement.

## Parking (planned)

`parked()` lists the messages a server refused. `requeue(id)` will put one back in the queue.
