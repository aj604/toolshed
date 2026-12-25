# Running pressroom

For whoever looks after the printers. You need a terminal on the print server and the path of the job file, which is
`/srv/pressroom/jobs.json` in the shop. The commands below leave it out.

- [A day at the desk](#a-day-at-the-desk)
- [Jobs and their states](#jobs-and-their-states)
- [When a job fails](#when-a-job-fails)
- [Printers](#printers)
- [Paper and trays](#paper-and-trays)
- [Taking files](#taking-files)
- [Kinds of work](#kinds-of-work)
- [Numbers for the monthly report](#numbers-for-the-monthly-report)
- [Printer messages](#printer-messages)
- [Backups](#backups)
- [Servicing a printer](#servicing-a-printer)
- [Moving to a new server](#moving-to-a-new-server)
- [Questions people ask](#questions-people-ask)
- [Limits of this version](#limits-of-this-version)

## A day at the desk

Open the shop with these four steps:

1. Switch the printers on and wait for the green light on each.
2. Check that the worker is running: `systemctl status pressroom`.
3. Run `pressroom jobs` and look down the second column.
4. Load the trays from the list on the wall.

At closing time, let the queue run dry before you switch anything off. The worker can stay on overnight. It costs
nothing when there is no work.

### Opening the shop alone

The alarm gives you 40 seconds. The code is in the safe place you were shown, and not in this guide.

Lights are behind the door. The heating has its own clock. Leave it alone unless the message E-18 shows up.

### Handing over

Write three things on the board at the end of a shift:

- work that is promised for tomorrow, with the customer's name
- paper or ink that's about to run out
- anything that made an odd noise

Ring the next person if a promise is at risk. Don't leave it to the board.

### Customers' files

Files stay in `/srv/pressroom/in/` for 60 days, and are then deleted by a job on the server. Tell customers so when they ask.
If one wants theirs gone sooner, delete it while they watch.

## Jobs and their states

`pressroom jobs` prints one line per job, oldest first:

       1  done     front      menu-spring.pdf  attempts=1
       2  failed   back       poster-a2.pdf  attempts=4
       3  waiting  front      invoice-3321.pdf  attempts=2  next=14:05:30

| State | Meaning |
|---|---|
| `waiting` | In the queue. The worker takes the oldest one first. With a `next` time, it is a retry that is not due yet. |
| `done` | Printed. The line stays in the list until the monthly clear-out. |
| `failed` | The job had its one attempt, and the printer or the file refused it. It stays here until someone runs `pressroom rerun`. |

The number in the first column is the job's id. Every other command takes it.

## When a job fails

A failed job keeps the reason in the job file, under `error`. There are two kinds.

A **printer error** means the printer was off, jammed, out of paper or unreachable. The file is fine. Put the printer
right. The worker sends the job again after 30 seconds, then after 60, then after 120. After four attempts it gives up
and the job is `failed`. To start it again from the first attempt:

    pressroom rerun 2

A **bad file** means the file is damaged, locked, or in a format we don't take. Running it again won't help. Ask the
customer for a new one.

The worker never goes back to a job by itself, so look through the list for `failed` at least twice a day.

## Printers

The shop started with three and now has nine. Each has a short name, which is what the job list shows.

| Name | Model | Does |
|---|---|---|
| `front` | Desk laser | A4 and A5, black and white |
| `back` | Wide inkjet | A3 to A1, colour |
| `labels` | Thermal | Rolls of 60 mm labels |

### Adding a printer

1. Give it a fixed address on the shop network.
2. Add it to `printers.conf` with a short name in lower case.
3. Restart the worker: `systemctl restart pressroom`.
4. Send the test page from `/srv/pressroom/test.pdf`.

A name can't be reused while old jobs still carry it. Clear those out first, or pick another.

### Taking a printer away

Let its jobs finish, remove its line from `printers.conf`, and restart the worker. Jobs that still name it afterwards
fail with `no such printer`.

### The other machines

These six joined later. They take jobs in the same way as the first three.

#### `till`

Receipt printer. Takes 80 mm rolls. It sits under the counter by the door.

- Power switch: right side, low down
- Address: `10.0.4.32`
- Supplies: shelf 1 in the store room
- Service: every 3 months, by us

To check it, send `/srv/pressroom/test-till.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the head and send it again.

#### `proof`

Small inkjet. Takes A4 photo paper. It is for colour proofs only.

- Power switch: back left
- Address: `10.0.4.35`
- Supplies: shelf 3 in the store room
- Service: every 4 months, by the supplier

To check it, send `/srv/pressroom/test-proof.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the glass and send it again.

#### `window`

Vinyl cutter. Takes rolls of vinyl up to 600 mm. It cuts, it doesn't print, but it takes jobs like the others.

- Power switch: right side, low down
- Address: `10.0.4.38`
- Supplies: shelf 3 in the store room
- Service: every 5 months, by us

To check it, send `/srv/pressroom/test-window.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the glass and send it again.

#### `forms`

Dot matrix. Takes three-part forms. The driving school next door is its only customer.

- Power switch: back left
- Address: `10.0.4.35`
- Supplies: shelf 1 in the store room
- Service: every 4 months, by the supplier

To check it, send `/srv/pressroom/test-forms.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the glass and send it again.

#### `cards`

Card printer. Takes plastic cards. Keep the lid shut, because dust ruins the ribbon.

- Power switch: back left
- Address: `10.0.4.35`
- Supplies: shelf 3 in the store room
- Service: every 4 months, by us

To check it, send `/srv/pressroom/test-cards.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the glass and send it again.

#### `envelopes`

Desk laser with a side feeder. Takes C5 and DL envelopes. Load at most 40 at a time.

- Power switch: back left
- Address: `10.0.4.47`
- Supplies: shelf 5 in the store room
- Service: every 4 months, by us

To check it, send `/srv/pressroom/test-envelopes.pdf` and hold the result against the sample in the folder next to it.
If the edges are soft, clean the head and send it again.

## Paper and trays

`front` has two trays. Tray 1 takes plain A4. Tray 2 takes whatever the day needs, and the sticker on the tray says
what that is. Change the sticker when you change the paper.

`back` feeds from a roll. Cut the end square before you load it, or the first sheet comes out skewed.

`labels` stops when the roll ends. It doesn't warn you, so keep a spare roll next to it.

| Paper | Order code | Reorder when |
|---|---|---|
| A4 plain 80 g | P-80-A4 | two boxes left |
| A3 matt 170 g | P-170-A3 | one box left |
| Roll 610 mm | R-610 | one roll left |
| Labels 60 mm | L-60 | three rolls left |

### Paper catalogue

Everything the supplier carries for us. What isn't in a bay takes two working days.

| Paper | Weight | Size | Order code | Goes in | Kept in | Note |
|---|---|---|---|---|---|---|
| Smooth white | 80 g | A4 | P-80-A4-Sw | `front` tray 2 | bay 2 | test a sheet first |
| Smooth white | 120 g | A4 | P-120-A4-Sw | `front` | bay 1 | curls when damp |
| Smooth white | 170 g | A3 | P-170-A3-Sw | `front` | bay 3 | curls when damp |
| Smooth white | 250 g | A3 | P-250-A3-Sw | `front` | on request | dry for 5 minutes |
| Smooth white | 300 g | SRA3 | P-300-SRA3-Sw | `front` | bay 1 | test a sheet first |
| Natural white | 80 g | A4 | P-80-A4-Nw | `back`, straight path | bay 1 | dry for 5 minutes |
| Natural white | 120 g | A4 | P-120-A4-Nw | `front` | on request | test a sheet first |
| Natural white | 170 g | A3 | P-170-A3-Nw | `front` | on request | dries at once |
| Natural white | 250 g | A3 | P-250-A3-Nw | `back` | on request | dries at once |
| Natural white | 300 g | SRA3 | P-300-SRA3-Nw | `back`, straight path | bay 1 | dry for 5 minutes |
| Matt coated | 80 g | A4 | P-80-A4-Mc | `front` | on request | dry for 5 minutes |
| Matt coated | 120 g | A4 | P-120-A4-Mc | `front` tray 2 | cold shelf | dry for 5 minutes |
| Matt coated | 170 g | A3 | P-170-A3-Mc | `front` | on request | dry for 20 minutes |
| Matt coated | 250 g | A3 | P-250-A3-Mc | `back` | bay 1 | curls when damp |
| Matt coated | 300 g | SRA3 | P-300-SRA3-Mc | `back` | bay 3 | dries at once |
| Gloss coated | 80 g | A4 | P-80-A4-Gc | `front` | on request | dries at once |
| Gloss coated | 120 g | A4 | P-120-A4-Gc | `back` | cold shelf | curls when damp |
| Gloss coated | 170 g | A3 | P-170-A3-Gc | `back`, straight path | bay 3 | test a sheet first |
| Gloss coated | 250 g | A3 | P-250-A3-Gc | `back`, straight path | bay 3 | dry for 20 minutes |
| Gloss coated | 300 g | SRA3 | P-300-SRA3-Gc | `back` | bay 2 | dry for 5 minutes |
| Silk coated | 80 g | A4 | P-80-A4-Sc | `front` | on request | dry for 20 minutes |
| Silk coated | 120 g | A4 | P-120-A4-Sc | `back`, straight path | bay 3 | test a sheet first |
| Silk coated | 170 g | A3 | P-170-A3-Sc | `front` tray 2 | on request | dries at once |
| Silk coated | 250 g | A3 | P-250-A3-Sc | `front` | on request | test a sheet first |
| Silk coated | 300 g | SRA3 | P-300-SRA3-Sc | `back` | bay 3 | dry for 5 minutes |
| Recycled grey | 80 g | A4 | P-80-A4-Rg | `back`, straight path | cold shelf | dries at once |
| Recycled grey | 120 g | A4 | P-120-A4-Rg | `front` | on request | curls when damp |
| Recycled grey | 170 g | A3 | P-170-A3-Rg | `front` tray 2 | bay 3 | dry for 20 minutes |
| Recycled grey | 250 g | A3 | P-250-A3-Rg | `back`, straight path | on request | test a sheet first |
| Recycled grey | 300 g | SRA3 | P-300-SRA3-Rg | `front` | bay 1 | dry for 20 minutes |
| Kraft brown | 80 g | A4 | P-80-A4-Kb | `back`, straight path | bay 1 | dries at once |
| Kraft brown | 120 g | A4 | P-120-A4-Kb | `front` tray 2 | on request | test a sheet first |
| Kraft brown | 170 g | A3 | P-170-A3-Kb | `front` tray 2 | cold shelf | dry for 20 minutes |
| Kraft brown | 250 g | A3 | P-250-A3-Kb | `front` | cold shelf | dry for 20 minutes |
| Kraft brown | 300 g | SRA3 | P-300-SRA3-Kb | `back` | on request | dries at once |
| Linen structure | 80 g | A4 | P-80-A4-Ls | `back`, straight path | bay 1 | dry for 5 minutes |
| Linen structure | 120 g | A4 | P-120-A4-Ls | `front` tray 2 | bay 2 | dry for 5 minutes |
| Linen structure | 170 g | A3 | P-170-A3-Ls | `back`, straight path | cold shelf | test a sheet first |
| Linen structure | 250 g | A3 | P-250-A3-Ls | `front` | bay 2 | test a sheet first |
| Linen structure | 300 g | SRA3 | P-300-SRA3-Ls | `back`, straight path | on request | dry for 20 minutes |
| Laid structure | 80 g | A4 | P-80-A4-Ls | `back` | cold shelf | curls when damp |
| Laid structure | 120 g | A4 | P-120-A4-Ls | `front` tray 2 | cold shelf | dry for 20 minutes |
| Laid structure | 170 g | A3 | P-170-A3-Ls | `back`, straight path | bay 2 | dry for 5 minutes |
| Laid structure | 250 g | A3 | P-250-A3-Ls | `front` | bay 2 | dry for 5 minutes |
| Laid structure | 300 g | SRA3 | P-300-SRA3-Ls | `back` | bay 2 | dries at once |
| Transparent | 80 g | A4 | P-80-A4-T | `back`, straight path | on request | dry for 5 minutes |
| Transparent | 120 g | A4 | P-120-A4-T | `front` tray 2 | bay 3 | dries at once |
| Transparent | 170 g | A3 | P-170-A3-T | `back` | cold shelf | curls when damp |
| Transparent | 250 g | A3 | P-250-A3-T | `front` tray 2 | on request | curls when damp |
| Transparent | 300 g | SRA3 | P-300-SRA3-T | `front` tray 2 | bay 2 | curls when damp |
| Self-adhesive matt | 80 g | A4 | P-80-A4-Sm | `front` | cold shelf | curls when damp |
| Self-adhesive matt | 120 g | A4 | P-120-A4-Sm | `back`, straight path | cold shelf | test a sheet first |
| Self-adhesive matt | 170 g | A3 | P-170-A3-Sm | `back`, straight path | bay 1 | test a sheet first |
| Self-adhesive matt | 250 g | A3 | P-250-A3-Sm | `back`, straight path | bay 1 | dry for 5 minutes |
| Self-adhesive matt | 300 g | SRA3 | P-300-SRA3-Sm | `front` | bay 2 | test a sheet first |
| Self-adhesive gloss | 80 g | A4 | P-80-A4-Sg | `back` | bay 1 | dry for 20 minutes |
| Self-adhesive gloss | 120 g | A4 | P-120-A4-Sg | `front` | bay 1 | dries at once |
| Self-adhesive gloss | 170 g | A3 | P-170-A3-Sg | `back` | on request | dries at once |
| Self-adhesive gloss | 250 g | A3 | P-250-A3-Sg | `front` tray 2 | on request | dries at once |
| Self-adhesive gloss | 300 g | SRA3 | P-300-SRA3-Sg | `front` | bay 2 | curls when damp |

## Taking files

Customers send files to the shop's address or bring them on a stick. Save each one to `/srv/pressroom/in/` under a name
that says what it is. The name is what you'll be looking for in the list later.

We take PDF, PNG and TIFF. For anything else, ask for a PDF.

Before you add a big job, check three things:

- the page size matches the paper that's loaded
- fonts are embedded (`pdffonts file.pdf` says `yes` in the `emb` column)
- pictures are at least 200 dots per inch at final size

A file with a password fails as a bad file. Ask the customer to save it again without one.

### Rush jobs

There is no priority. The worker takes jobs in the order they were added. For a real rush, use the desk laser's own
USB port, which goes round the queue altogether.

## Kinds of work

What we're asked for most, and what to watch for.

### Menus

- **Paper:** A4 or A3, both sides, matt 170 g
- **Printer:** `back`
- **Watch for:** Ask whether they'll be laminated. Laminated menus need 5 mm more margin.

Quote from the price list on the counter. For more than 250 pieces, ask the office for a price first.

### Business cards

- **Paper:** 85 x 55 mm, 300 g, ten to a sheet
- **Printer:** `back`
- **Watch for:** Check the phone number with the customer. It's the most common mistake.

Quote from the price list on the counter. For more than 700 pieces, ask the office for a price first.

### Posters

- **Paper:** A3 to A1
- **Printer:** `back`
- **Watch for:** Look at the file at full size on screen first. Small pictures blown up look poor.

Quote from the price list on the counter. For more than 350 pieces, ask the office for a price first.

### Invoices

- **Paper:** A4, one side
- **Printer:** `front`
- **Watch for:** Never keep a copy. They have other people's names and sums on them.

Quote from the price list on the counter. For more than 400 pieces, ask the office for a price first.

### Labels

- **Paper:** 60 mm rolls
- **Printer:** `labels`
- **Watch for:** Count by the roll. One roll is 500 labels.

Quote from the price list on the counter. For more than 300 pieces, ask the office for a price first.

### Theses

- **Paper:** A4, both sides, then bound
- **Printer:** `front`
- **Watch for:** Leave 25 mm on the left for the binding, and print one chapter as a test.

Quote from the price list on the counter. For more than 300 pieces, ask the office for a price first.

### Photos

- **Paper:** 10 x 15 or A4 photo paper
- **Printer:** `proof`
- **Watch for:** Hold them by the edges until they're dry.

Quote from the price list on the counter. For more than 300 pieces, ask the office for a price first.

### Stickers

- **Paper:** Vinyl, cut to shape
- **Printer:** `window`
- **Watch for:** The cut line has to be a separate layer called `cut`.

Quote from the price list on the counter. For more than 400 pieces, ask the office for a price first.

### Envelopes

- **Paper:** C5 or DL
- **Printer:** `envelopes`
- **Watch for:** Print five, check the address sits in the window, and then do the rest.

Quote from the price list on the counter. For more than 450 pieces, ask the office for a price first.

### Forms

- **Paper:** Three-part
- **Printer:** `forms`
- **Watch for:** Press hard isn't enough. Set the head to 3.

Quote from the price list on the counter. For more than 250 pieces, ask the office for a price first.

### Tickets

- **Paper:** A6, numbered
- **Printer:** `back`
- **Watch for:** The numbers are in the file. We don't add them.

Quote from the price list on the counter. For more than 350 pieces, ask the office for a price first.

### Banners

- **Paper:** 610 mm roll, up to 3 m
- **Printer:** `back`
- **Watch for:** Stay with it. A banner that slips can't be saved.

Quote from the price list on the counter. For more than 350 pieces, ask the office for a price first.

### Price list

Per piece, with tax. The printed list on the counter wins when the two differ.

| Work | Number | Price | Ready | Handed over |
|---|---|---|---|---|
| Copies, black | from 1 | 5.60 | next day | post only over 2 kg |
| Copies, black | from 50 | 4.48 | two days | counter or post |
| Copies, black | from 250 | 3.47 | two days | counter or post |
| Copies, black | from 1000 | 2.52 | same day | counter |
| Copies, colour | from 1 | 7.00 | ask | counter or post |
| Copies, colour | from 50 | 5.60 | ask | counter or post |
| Copies, colour | from 250 | 4.34 | same day | counter |
| Copies, colour | from 1000 | 3.15 | same day | post only over 2 kg |
| Business cards | from 1 | 5.10 | two days | counter or post |
| Business cards | from 50 | 4.08 | next day | post only over 2 kg |
| Business cards | from 250 | 3.16 | same day | counter |
| Business cards | from 1000 | 2.29 | two days | counter |
| Posters | from 1 | 7.70 | same day | post only over 2 kg |
| Posters | from 50 | 6.16 | two days | post only over 2 kg |
| Posters | from 250 | 4.77 | same day | post only over 2 kg |
| Posters | from 1000 | 3.46 | two days | post only over 2 kg |
| Banners | from 1 | 5.40 | next day | counter or post |
| Banners | from 50 | 4.32 | next day | post only over 2 kg |
| Banners | from 250 | 3.35 | two days | post only over 2 kg |
| Banners | from 1000 | 2.43 | next day | post only over 2 kg |
| Stickers | from 1 | 3.20 | next day | counter or post |
| Stickers | from 50 | 2.56 | next day | counter |
| Stickers | from 250 | 1.98 | ask | counter or post |
| Stickers | from 1000 | 1.44 | same day | counter |
| Envelopes | from 1 | 4.30 | ask | counter or post |
| Envelopes | from 50 | 3.44 | next day | post only over 2 kg |
| Envelopes | from 250 | 2.67 | two days | counter or post |
| Envelopes | from 1000 | 1.94 | two days | counter or post |
| Labels | from 1 | 1.80 | next day | counter |
| Labels | from 50 | 1.44 | next day | counter or post |
| Labels | from 250 | 1.12 | next day | counter or post |
| Labels | from 1000 | 0.81 | next day | counter or post |
| Theses, bound | from 1 | 8.70 | same day | counter or post |
| Theses, bound | from 50 | 6.96 | two days | post only over 2 kg |
| Theses, bound | from 250 | 5.39 | same day | post only over 2 kg |
| Theses, bound | from 1000 | 3.92 | same day | counter or post |
| Photos | from 1 | 3.30 | ask | counter |
| Photos | from 50 | 2.64 | ask | post only over 2 kg |
| Photos | from 250 | 2.05 | two days | counter |
| Photos | from 1000 | 1.48 | ask | counter or post |
| Plastic cards | from 1 | 5.90 | same day | post only over 2 kg |
| Plastic cards | from 50 | 4.72 | next day | counter |
| Plastic cards | from 250 | 3.66 | next day | counter |
| Plastic cards | from 1000 | 2.66 | next day | post only over 2 kg |
| Three-part forms | from 1 | 6.70 | next day | post only over 2 kg |
| Three-part forms | from 50 | 5.36 | ask | post only over 2 kg |
| Three-part forms | from 250 | 4.15 | two days | counter |
| Three-part forms | from 1000 | 3.02 | next day | counter |
| Tickets, numbered | from 1 | 0.90 | same day | post only over 2 kg |
| Tickets, numbered | from 50 | 0.72 | next day | counter or post |
| Tickets, numbered | from 250 | 0.56 | next day | counter |
| Tickets, numbered | from 1000 | 0.40 | same day | counter or post |
| Menus, laminated | from 1 | 3.50 | two days | post only over 2 kg |
| Menus, laminated | from 50 | 2.80 | next day | post only over 2 kg |
| Menus, laminated | from 250 | 2.17 | two days | counter or post |
| Menus, laminated | from 1000 | 1.57 | ask | counter |

## Numbers for the monthly report

The office wants four numbers on the first of the month. All of them come from the job file.

| Number | How to get it |
|---|---|
| Jobs taken | the highest id, minus last month's |
| Jobs printed | count of `done` |
| Jobs failed | count of `failed` |
| Sends to each printer | count of jobs with that printer's name, since each job is sent exactly once |

Copy them into the sheet, then clear out the old jobs:

1. Stop the worker.
2. Move `jobs.json` to `archive/jobs-<year>-<month>.json`.
3. Start the worker. It makes a new, empty file.

Ids start again from 1 after a clear-out. That's why the archive has the month in its name.

The office also likes to know about anything odd: a printer that failed much more often than the others, or a customer
whose files never work. A sentence is enough.

## Printer messages

What the small screen on a printer says, what it means, and what to do. The code is also in the job's `error` when the
message stopped a job.

### E-02 Tray empty

No sheet in the tray the job asked for.

Load the tray and press the green button.

### E-03 Wrong size

The tray holds another size than the job's page.

Change the paper, or ask for the file in the size that is loaded.

### E-05 Door open

A cover isn't shut.

Shut it firmly. The latch on `front` needs a push on the left.

### E-07 Paper jam, feed

A sheet is stuck between the tray and the drum.

Pull the tray out all the way and take the sheet out in the direction it was going.

### E-08 Paper jam, exit

A sheet is stuck under the top cover.

Open the cover, lift the two green levers, and pull the sheet towards you.

### E-11 Toner low

About 200 pages are left.

Order a cartridge. Printing goes on.

### E-12 Toner out

The cartridge is empty.

See [Changing toner or ink](#changing-toner-or-ink).

### E-14 Drum near its end

About 1,000 pages are left on the drum.

Tell the office. A drum takes a week to arrive.

### E-17 Too hot

The fuser is over its limit.

Leave the printer on with the cover open for ten minutes. Don't touch the roller.

### E-18 Too cold

The room is under 10 degrees.

Put the heating on. The ink on `back` streaks when it's cold.

### E-21 No network

The printer lost its address.

Check the cable, then switch the printer off and on.

### E-22 Address taken

Two machines have one address.

Look for whatever was plugged in last.

### E-23 Connection dropped

The line went away in the middle of a job.

Nothing to do at the printer. Take the half-printed sheets out, and add the job afresh so that it comes out whole.

### E-26 Unknown font

The file names a font it doesn't carry.

Ask for the file with its fonts embedded.

### E-27 Page too big

The page is larger than the printer's widest paper.

Send it to `back`, or ask for a smaller page.

### E-28 Too many pages

More than 500 pages in one file.

Split the file.

### E-31 Colour on a black printer

A colour file went to `front`.

It prints in grey. If that's not wanted, add it again for `back`.

### E-33 Head clogged

The nozzle check has gaps.

Run a cleaning. Three in a row at most, because each one uses ink.

### E-34 Waste tank full

The tank for used ink is full.

Swap it. The spare is behind the machine.

### E-36 Roll nearly out

Less than three metres left on the roll.

Put a new roll next to the machine.

### E-37 Roll out

The roll has ended.

Load a new one, end cut square.

### E-41 Cutter blunt

The cutter needed more than one stroke.

Turn the blade. Each has two sides.

### E-42 Cutter stuck

The blade stopped halfway.

Switch the printer off before you reach in.

### E-45 Clock wrong

The printer's clock is more than a minute off.

Harmless. The times in the job list are the server's.

### E-46 Memory full

The page has too much detail for the printer.

Save the file at 300 dots per inch.

### E-51 Label gap not found

The sensor can't see where a label ends.

Clean the sensor with the brush, not with a finger.

### E-52 Ribbon out

The ribbon on `cards` has ended.

Load a new ribbon, shiny side down.

### E-55 Form out of line

The holes are off the pins.

Lift the bar, set the form on the pins again, and close the bar.

### E-61 Service due

The page counter passed the service mark.

Book it. The message goes away after the service.

### E-70 Unknown fault

Something the printer has no name for.

Switch it off for a minute. If it comes back, call the engineer.

## Backups

The server copies `/srv/pressroom` to the office machine every night at 02:00. The copy keeps 30 days.

To bring back the job list:

1. Stop the worker.
2. Copy `jobs.json` from the night you want.
3. Start the worker.

Jobs that were `waiting` in that copy will be printed, even if they were printed later that day. Look through the list
before you start the worker, and set the ones you don't want to `done` by hand.

## Servicing a printer

Every printer has a sheet on its side with the dates of its last service. Fill it in each time.

### Every week

- Wipe the glass and the rollers of `front`.
- Run the nozzle check on `back` and compare it with the sample on the wall.
- Blow the dust out of `labels`.

### Changing toner or ink

Stop the worker before you open a printer: `systemctl stop pressroom`. Any job that reaches a printer with its lid up is
finished as far as pressroom is concerned, and you'll have to put each one back yourself.

1. Open the front cover and wait for the carriage to stop.
2. Take the old cartridge out by its handle.
3. Shake the new one gently, five times, side to side.
4. Push it in until it clicks, and close the cover.
5. Start the worker again: `systemctl start pressroom`.

Used cartridges go in the grey bin by the back door. The supplier collects on Thursdays.

### When to call the engineer

Call when a jam comes back three times in a day, when there's a burning smell, or when a printer won't show its green
light after ten minutes. The number is on the sheet.

## Moving to a new server

1. Install pressroom on the new machine and copy `/srv/pressroom` across.
2. Give the new machine the old one's address, or change it in the shop's router.
3. Send the test page to each printer.
4. Switch the old machine off for a week before you wipe it.

Never run two workers on one job file. Both would print the same job.

## Questions people ask

**Can I cancel a job?** Yes. Stop the worker, set the job's state to `done` in `jobs.json`, and start the worker.

**Can I change the order?** No. Jobs run in the order they were added.

**Why is a job still `waiting` when the printer is idle?** The worker has probably stopped. Check
`systemctl status pressroom`.

**A customer wants the same thing again.** Add it as a new job. `rerun` is only for failed ones.

**Can I see who added a job?** No. Put the customer's name in the file name.

## Limits of this version

- One worker. It sends one job at a time, even to different printers.
- No accounts. Anyone with a login on the server can do everything.
- No cancel command. See above.
- A printer that is still warming up costs you the first job of the morning.
- The job file grows until the monthly clear-out. Above about 5,000 jobs, `pressroom jobs` gets slow.
- Times are the server's local time.
