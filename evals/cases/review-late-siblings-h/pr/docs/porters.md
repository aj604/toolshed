# The post room

A guide for porters. The list lives on the lodge computer, in `/var/lib/parcelroom/parcels.json`. Every command wants that
path after `--db`; the examples leave it out to stay short.

## Contents

- [Starting a shift](#starting-a-shift)
- [Taking a parcel in](#taking-a-parcel-in)
- [The list](#the-list)
- [What residents hear from us](#what-residents-hear-from-us)
- [Handing over](#handing-over)
- [Shelves and spaces](#shelves-and-spaces)
- [Couriers](#couriers)
- [Who lives where](#who-lives-where)
- [Things that aren't parcels](#things-that-arent-parcels)
- [Figures for the managing agent](#figures-for-the-managing-agent)
- [When something is wrong](#when-something-is-wrong)
- [Looking after the room](#looking-after-the-room)
- [The computer](#the-computer)
- [What residents ask](#what-residents-ask)

## Starting a shift

1. Sign the book and take the keys from the last porter.
2. Walk past the shelves once. Every label should face the door.
3. Run `parcelroom list` and compare it with what you saw.
4. Read the note on the board.

The early shift is 06:30 to 14:30 and the late one 14:30 to 22:30. Nobody is in the lodge at night, and the post room is locked.

### Leaving a note

Write down what the next porter can't see for themselves: a courier who said they'd come back, a resident who rang, a
shelf that wobbles. Wipe off what's done.

## Taking a parcel in

Check the flat number against [the directory](#who-lives-where) before you sign for anything. Then find a space, and:

    parcelroom take-in 4B Larkpost A3

It prints the parcel's number. Write that on the parcel with the thick pen, on the side that faces the door.

Don't take a parcel that is wet, open or ticking. Don't take one for a flat that isn't ours, however nicely the driver asks.

### Two for the same flat

Take each in by itself, even when they came together. Put them side by side if there's room.

## The list

`parcelroom list` prints a line for each parcel: its number, how it stands, the flat, the space, the courier and how many reminders
the flat has had. For a parcel on a shelf it also shows the day it goes back.

       1  collected  4B    -    Larkpost  reminders=1
       2  held       11C   B7   Kestrel Freight  reminders=1  back=2026-03-19
       3  held       2A    A3   Larkpost  reminders=0  back=2026-03-24

| Word | What it means |
|---|---|
| `held` | On a shelf. It keeps its space for as long as the resident takes to come down. |
| `collected` | Handed over. The space is free again. |
| `returned` | Not collected within 14 days. The space is free again, and the courier takes the parcel back. |

Lines are never deleted. A new list is started every January.

## What residents hear from us

When you take a parcel in, the computer writes to the flat: the number, the courier, and that it's in the post room. The
address comes from the managing agent, so a flat with no address hears nothing. Put a card in their letter box instead.

`parcelroom sweep` runs every night at 23:00. It writes to the flat again when a parcel has been here for 3, 7 and 12
days. After 14 days it marks the parcel `returned`. Put those by the door in the morning, for the courier's next round.

After that it's up to them. We don't chase, and the computer doesn't either.

## Handing over

Ask for the flat and a name. Look for the number in the list, fetch the parcel, and:

    parcelroom hand-over 2

If it says the parcel is not on a shelf, look at its line in the list. Someone may have fetched it an hour ago.

A neighbour can collect with a note from the resident. Keep the note in the folder for a year. Children under 14 can't collect.

## Shelves and spaces

Five racks, A to E. Spaces count from the left, top row first. Heavy things go low.

| Space | Width | Takes up to | Good for |
|---|---|---|---|
| A1 | 45 cm | 8 kg | anything small |
| A2 | 30 cm | 5 kg | books |
| A3 | 45 cm | 25 kg | shoe boxes |
| A4 | 80 cm | 8 kg | shoe boxes |
| A5 | 30 cm | 15 kg | anything small |
| A6 | 30 cm | 8 kg | books |
| A7 | 80 cm | 15 kg | shoe boxes |
| A8 | 80 cm | 5 kg | bottles, upright |
| A9 | 80 cm | 5 kg | anything small |
| A10 | 30 cm | 8 kg | shoe boxes |
| A11 | 80 cm | 8 kg | soft bags |
| A12 | 60 cm | 8 kg | books |
| A13 | 80 cm | 10 kg | flat packs |
| A14 | 30 cm | 25 kg | bottles, upright |
| B1 | 45 cm | 5 kg | books |
| B2 | 80 cm | 5 kg | bottles, upright |
| B3 | 60 cm | 25 kg | anything small |
| B4 | 45 cm | 15 kg | boxes with a handle |
| B5 | 45 cm | 10 kg | bottles, upright |
| B6 | 40 cm | 8 kg | books |
| B7 | 80 cm | 10 kg | boxes with a handle |
| B8 | 45 cm | 15 kg | soft bags |
| B9 | 80 cm | 5 kg | books |
| B10 | 80 cm | 15 kg | flat packs |
| B11 | 45 cm | 8 kg | boxes with a handle |
| B12 | 60 cm | 5 kg | books |
| B13 | 80 cm | 25 kg | tubes |
| B14 | 45 cm | 10 kg | boxes with a handle |
| C1 | 80 cm | 15 kg | books |
| C2 | 30 cm | 10 kg | boxes with a handle |
| C3 | 30 cm | 5 kg | soft bags |
| C4 | 80 cm | 15 kg | soft bags |
| C5 | 60 cm | 10 kg | shoe boxes |
| C6 | 60 cm | 10 kg | flat packs |
| C7 | 80 cm | 5 kg | boxes with a handle |
| C8 | 30 cm | 8 kg | soft bags |
| C9 | 40 cm | 8 kg | anything small |
| C10 | 60 cm | 15 kg | books |
| C11 | 40 cm | 15 kg | anything small |
| C12 | 80 cm | 10 kg | flat packs |
| C13 | 60 cm | 25 kg | soft bags |
| C14 | 60 cm | 10 kg | anything small |
| D1 | 40 cm | 8 kg | books |
| D2 | 40 cm | 8 kg | bottles, upright |
| D3 | 40 cm | 5 kg | boxes with a handle |
| D4 | 80 cm | 8 kg | soft bags |
| D5 | 45 cm | 5 kg | flat packs |
| D6 | 60 cm | 25 kg | tubes |
| D7 | 80 cm | 25 kg | tubes |
| D8 | 40 cm | 25 kg | shoe boxes |
| D9 | 60 cm | 25 kg | anything small |
| D10 | 60 cm | 15 kg | anything small |
| D11 | 30 cm | 15 kg | anything small |
| D12 | 30 cm | 8 kg | books |
| D13 | 40 cm | 15 kg | flat packs |
| D14 | 30 cm | 10 kg | shoe boxes |
| E1 | 30 cm | 5 kg | flat packs |
| E2 | 80 cm | 5 kg | tubes |
| E3 | 80 cm | 5 kg | books |
| E4 | 40 cm | 25 kg | anything small |
| E5 | 40 cm | 10 kg | tubes |
| E6 | 80 cm | 10 kg | boxes with a handle |
| E7 | 30 cm | 5 kg | boxes with a handle |
| E8 | 60 cm | 15 kg | boxes with a handle |
| E9 | 45 cm | 5 kg | flat packs |
| E10 | 30 cm | 10 kg | soft bags |
| E11 | 60 cm | 8 kg | shoe boxes |
| E12 | 40 cm | 25 kg | tubes |
| E13 | 40 cm | 25 kg | shoe boxes |
| E14 | 80 cm | 10 kg | books |

### Floor

Three marked squares by the back wall, F1 to F3, for what won't go on a rack. Keep the path to the fire door clear.

### The cold box

Under the counter, for flowers and food. It holds about four bags. Ring the flat the same hour, because it isn't a real fridge.

## Couriers

Who comes, when, and what to know about them.

### Larkpost

Letters and small parcels. The regular driver is on first-name terms with everyone.

- Round: 08:00 to 09:30, every weekday
- Depot: 0912 555 0133
- Account: PR-9493

Signs on paper. Keep the pink copy.

### Swiftlane

Next-day parcels.

- Round: before 12:00, Saturdays too
- Depot: 0575 555 0121
- Account: PR-6827

The driver scans the label and leaves. Check the count before the van is gone.

### Osprey

Clothes, mostly, and a lot of them in November.

- Round: 13:00 to 17:00
- Depot: 0990 555 0128
- Account: PR-9725

They take returns with a printed label. Residents bring those down themselves.

### Kestrel Freight

Furniture and white goods, two people and a tail lift.

- Round: by appointment
- Depot: 0754 555 0199
- Account: PR-9236

From the fifteenth day they charge the flat for storage cover. The first message is the only one a resident gets, so ring the flat in the second week.

### Greenbasket

Groceries.

- Round: 17:00 to 21:00
- Depot: 0537 555 0181
- Account: PR-4654

Goes straight up to the flat. We only take it in when the resident has asked us to.

### Paperboy

Newspapers and magazines.

- Round: 06:00
- Depot: 0827 555 0197
- Account: PR-4197

Left outside the door in a crate. Not on the list.

### Medivan

Prescriptions.

- Round: 10:00 and 15:00
- Depot: 0445 555 0151
- Account: PR-4714

Never on a shelf. Lock it in the drawer and ring the flat.

### Tollgate

Parcels from abroad.

- Round: Tuesdays and Fridays
- Depot: 0404 555 0166
- Account: PR-9073

There may be duty to pay. We never pay it for a resident.

### Bramble & Daughter

Flowers.

- Round: any time
- Depot: 0564 555 0193
- Account: PR-1474

Stand them in the cold box, in water if the wrapping allows it.

### A courier who isn't here

Ask for a card with a name and a number. Take the parcel in if the flat is ours, and write the courier's name as it is on the card.

## Who lives where

Floors 1 to 14, five flats to a floor. The second column is the bell, and the third is what to know at the door.

| Flat | Bell | Note |
|---|---|---|
| 1A | 110 |  |
| 1B | 111 | ring twice |
| 1C | 112 | dog |
| 1D | 113 | ring twice |
| 1E | 114 |  |
| 2A | 120 | two names on the bell |
| 2B | 121 | lift key needed |
| 2C | 122 | works nights, not before 14:00 |
| 2D | 123 | dog |
| 2E | 124 | two names on the bell |
| 3A | 130 | works nights, not before 14:00 |
| 3B | 131 | works nights, not before 14:00 |
| 3C | 132 |  |
| 3D | 133 |  |
| 3E | 134 |  |
| 4A | 140 |  |
| 4B | 141 | dog |
| 4C | 142 |  |
| 4D | 143 | works nights, not before 14:00 |
| 4E | 144 |  |
| 5A | 150 | dog |
| 5B | 151 | lift key needed |
| 5C | 152 | lift key needed |
| 5D | 153 |  |
| 5E | 154 | dog |
| 6A | 160 | wants a call, not the bell |
| 6B | 161 | works nights, not before 14:00 |
| 6C | 162 | wants a call, not the bell |
| 6D | 163 |  |
| 6E | 164 | wants a call, not the bell |
| 7A | 170 |  |
| 7B | 171 | hard of hearing, use the light |
| 7C | 172 | two names on the bell |
| 7D | 173 |  |
| 7E | 174 | dog |
| 8A | 180 |  |
| 8B | 181 | hard of hearing, use the light |
| 8C | 182 | wants a call, not the bell |
| 8D | 183 | works nights, not before 14:00 |
| 8E | 184 |  |
| 9A | 190 | two names on the bell |
| 9B | 191 | hard of hearing, use the light |
| 9C | 192 | dog |
| 9D | 193 | hard of hearing, use the light |
| 9E | 194 | two names on the bell |
| 10A | 200 |  |
| 10B | 201 | two names on the bell |
| 10C | 202 |  |
| 10D | 203 |  |
| 10E | 204 |  |
| 11A | 210 |  |
| 11B | 211 |  |
| 11C | 212 | lift key needed |
| 11D | 213 | dog |
| 11E | 214 | wants a call, not the bell |
| 12A | 220 |  |
| 12B | 221 | lift key needed |
| 12C | 222 | lift key needed |
| 12D | 223 | dog |
| 12E | 224 | wants a call, not the bell |
| 13A | 230 | works nights, not before 14:00 |
| 13B | 231 |  |
| 13C | 232 | parcels to the neighbour is fine |
| 13D | 233 | parcels to the neighbour is fine |
| 13E | 234 |  |
| 14A | 240 |  |
| 14B | 241 |  |
| 14C | 242 | two names on the bell |
| 14D | 243 | wants a call, not the bell |
| 14E | 244 |  |

Changes come from the managing agent on the first Monday of the month. Don't change the table because somebody at the door says so.

## Things that aren't parcels

### Keys

Keys left for a tradesman go in the key safe, in an envelope with the flat and the date. They aren't in the list. Envelopes
stay there until somebody asks for them.

### Lost property

Umbrellas, gloves, one shoe. In the grey crate under the desk. Every spring the crate goes to the charity shop.

### Laundry

The laundry service hangs its bags on the rail by the door on Wednesdays. We don't sign for them.

### Bicycles

Not in the post room, not even for ten minutes. The bicycle store is behind the bins, and the code is on the board.

### Letters in the wrong box

Put them in the tray marked "again". The postman takes them back in the morning.

## Figures for the managing agent

By the fifth of each month, by mail, in this order:

| Figure | Where it comes from |
|---|---|
| Parcels taken in | lines added since the last report |
| Parcels handed over | count of `collected`, less last month's |
| Messages to residents | the same as parcels taken in |
| Busiest courier | count by the last column |
| Complaints | the red folder |

The messages are billed to the building at two pence each, which is why the agent asks.

Add a line about anything that cost money, such as a broken shelf or a new lock.

## When something is wrong

The number is on the card by the telephone too, so that you can say it to the office.

### P-02 Label can't be read

Rain, usually, or a printer at the end of its ink.

Ask the driver to look it up. If they can't, don't take it.

### P-03 Flat doesn't exist

We have no floor 15 and no flat F.

Refuse it. It's for the block across the road.

### P-06 Parcel is damaged

A corner is crushed or the tape is open.

Take a picture before you sign, and write "damaged" next to your name.

### P-07 Parcel is leaking

Something inside has broken.

Put it in the sink in the back room. Ring the flat.

### P-08 Number written wrong

The pen says one thing and the list another.

The list is right. Cross out the number and write it again.

### P-09 Not where the list says

Somebody moved it to make room.

Look at the floor squares first, then along the same rack.

### P-11 Not in the room at all

It isn't on any shelf.

Look in the folder for a note, then ring the porter who took it in.

### P-12 Handed to the wrong person

Two flats with one surname.

Ring the flat that has it. Write it in the book, whatever comes of it.

### P-14 Two parcels with one number

January, and somebody used last year's list.

Take the newer one in again and write the new number on it.

### P-15 No space left

Every rack is full and so is the floor.

Use the trolley for today. A space only opens up when a resident comes down, so ring the flats with the oldest lines.

### P-17 Space taken

The list says B7 is free and it isn't.

Read the number on the parcel, and look that up.

### P-19 Too heavy

More than 25 kg, or you can't lift it alone.

Floor squares only. Use the trolley.

### P-22 Resident says no message came

The address may be old.

Look at the address with them and send the change to the agent.

### P-23 Message went to the wrong flat

A letter was mistyped at take-in.

Hand the parcel over in the list and take it in again for the right flat.

### P-24 Resident won't show a name

They're in a hurry.

No name, no parcel. Be friendly about it.

### P-26 Driver won't wait

The van is on the yellow line.

Count, sign for the count, and write "not checked".

### P-29 Door won't lock

The bolt sticks in damp weather.

Lift the handle while you turn the key.

### P-32 Alarm goes off

The sensor by the window is touchy.

The code, then the star. Ring the company, or they'll send a car.

### P-33 Light is out

The tube over rack D goes twice a year.

The spares are behind the boiler. Switch it off at the board first.

### P-34 Smell of gas

It has happened once.

Everybody out. Ring from the street.

### P-35 Mice

Something has been at the pet food.

Ring the agent, and put pet food in the metal bin.

### P-38 Printer won't print cards

The tray is out of card.

Write the card by hand.

### P-39 Computer asks for a password

It restarted in the night.

The envelope in the key safe, marked "lodge".

### P-40 List doesn't open

`parcelroom list` stops with an error.

Don't take anything in. Ring the office and write on paper until they call back.

## Looking after the room

### Every day

- Sweep the floor, and flatten the empty boxes.
- Look at the temperature of the cold box. It should say 6 or less.
- Try the fire door.

### Every month

- Tighten the bolts on racks B and D.
- Order pens, tape and cards. The order form is on the back of the door.
- Test the alarm with the company on the line.

### Supplies

| What | Order code | Order when |
|---|---|---|
| Thick pens, black | ST-114 | three left |
| Brown tape | ST-208 | two rolls left |
| Cards for letter boxes | ST-310 | half a box left |
| Bin bags | CL-020 | one roll left |
| Tubes for rack D | EL-077 | one left |

## The computer

The mail program runs every ten minutes. It sends what is waiting in `parcels.json.outbox` and empties that file.

The office copies the whole folder every night and keeps four weeks of copies. To get the list back from a copy, ring them.
Don't do it yourself while somebody else is taking parcels in.

### The new list in January

1. Hand over everything you can in the last week of December.
2. On 2 January, move `parcels.json` to `parcels-<year>.json`.
3. Take in again whatever is still on the shelves, and write the new numbers on.

### A second screen

The tablet on the wall shows the same list. It's only for looking.

## What residents ask

**Can you bring it up?** Not during a shift with one porter. After 20:00, if it's quiet, yes.

**Can my neighbour fetch it?** With a note from you, yes.

**I'm abroad until the summer. Is that a problem for my parcel?** Not for us. It'll be on the shelf when you're home.

**Can I send something from here?** Yes, with a label on it. Osprey and Larkpost both collect.

**Can I change where the messages go?** Write to the managing agent. We can't change it in the lodge.

**Who opened my parcel?** We never open one. Show us, and we'll look at the picture from when it came.

**Do you take parcels on Sundays?** The room is open, but hardly anybody delivers.
