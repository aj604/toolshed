# For shops: how to send us a refund

This page is for the people who connect a shop to the refund desk. The clerks don't need it.

## Before you start

Ask us for a key. You get one for trying things out and one for real refunds. Keep both out of your web pages.

Send calls from your server, not from the customer's browser. We refuse a call whose key we've seen in a browser.

## The call

`POST /refunds` with a JSON body:

    {"ref": "W-20088", "amount": 41.90, "reason": "Arrived broken", "contact": "customer@example.com"}

| Field | Needed | What to put in it |
|---|---|---|
| `ref` | yes | Your own order number, as it stands on the customer's invoice. To refund an order in parts, send one call for each part. |
| `amount` | yes | What the customer gets back, in your shop's currency, tax included. At most two decimals. |
| `reason` | yes | A sentence in the customer's own words. The screener reads it. |
| `contact` | no | An address for questions. We never write to it without asking you first. |
| `photos` | no | Up to five links. They have to stay open for 30 days. |

The answer is `202` and the refund's id. It means that we have it, not that it's approved.

## What happens then

1. The screener reads the call and writes a short note for the clerk.
2. The refund gets a place at the desk, or waits until one is free.
3. A clerk approves or denies it.
4. We call your `result` address with the id and the outcome.

Most refunds take under two hours in working time. We don't work on Sundays.

## When something goes wrong

| Answer | Meaning | What to do |
|---|---|---|
| `400` | The body isn't JSON, or a needed field is missing | Fix the call. The answer names the field. |
| `401` | The key is wrong, or it's the trial key | Check which of the two you're using. |
| `409` | We already have a call with this `Idempotency-Key` | Nothing. It was a repeat of your own call. |
| `413` | The body is over 64 kB | Send links instead of pictures. |
| `429` | More than 60 calls in a minute | Wait for the time in `Retry-After`. |
| `503` | We're closed for repairs | Try again in ten minutes. |

Send an `Idempotency-Key` with every call, and the same one when you try again. Without it, a call that timed out and was
sent twice gives the customer two refunds.

## Trying it out

With the trial key, the amount decides the outcome:

- under 10: approved at once
- from 10 to 100: approved after a minute
- over 100: denied after a minute

Trial refunds never reach a clerk.

## Changes

We tell you 60 days before we take a field away. New fields can turn up in our answers at any time, so skip the ones you
don't know.
