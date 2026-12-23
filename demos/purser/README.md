# Purser 0.2 | TS Meridian

A single-operator ledger for provisions and linen aboard a fictional training ship.
[Purser.cap](Purser.cap) contains the application and its headless checks. It uses
[Shroud](../../docs/SHROUD.md) for the interface. [Lookout](LOOKOUT.md) is a design
proposal only. Purser neither reads a camera nor runs a model.

![A partial delivery with 20 kg still outstanding](../images/purser/Delivery.png)

## Run on Linux

From the repository root, with the usual compiler prerequisites installed, run

```sh
make build/capstanc
bash demos/run.sh purser
bash demos/run.sh purser open
```

The first run builds with strict checks. Expect `PASS Purser` and a new
`build/demos/purser/checks-*/` containing six PNGs, four CSVs and a test journal.
Each test run needs a fresh output directory. The launcher supplies one.
Checks simulate taps and exercise journal replay without a display.
[Browse the six views](../images/README.md#purser).

The second run opens a Wayland window. Live demo state and exports go into
`build/demos/purser/`. **Cleaning the build directory removes that state.**
Close the app and back up `purser.log` before cleaning or changing versions.
Use one writer per directory. The app reads earlier PS01 inventory journals,
but earlier versions cannot replay the new request actions.

## A first exercise
1. In Inventory select Rice. The bar shows the fraction of its target already on hand, capped at 100%. In this example the shelf holds 12 kg and the target is 60 kg.
2. Switch to Requests and select Rice. The suggested request is 48 kg. Review and confirm. Nothing has been received. This creates a local reference only. Purser never contacts suppliers.
3. Select Delivery. Start at the full amount and press −10 twice. Review and confirm 28 kg. The shelf holds 40 kg and the outstanding balance is 20 kg. Close and reopen to see both.
4. Choose Cancel on the request line. Review and confirm the remaining 20 kg. The confirmation screen’s Cancel button instead dismisses the preview without saving. The shelf still holds 40 kg. In Journal match all three entries by their R number.
5. Open Stocktake. Use the quantity buttons, Set zero or Match on hand. Review shows the variance before replacing the balance. The next uncounted line is selected. Counts persist as journal entries. The progress ticks track this session only and reset on restart.
6. Export CSV in any view. The export replaces inventory.csv, stocktake.csv, requests.csv or journal.csv in the working directory. Request ID 0 means no associated request. Journal exports all entries oldest first. The on-screen journal starts with the newest eight. Tab cycles views and Escape dismisses a review.

## Rules
- Inventory Receive is for deliveries without an open request. Issue subtracts stock. Count replaces a balance. Quantities use whole units from 0 to 9,999. Zero is allowed only for physical counts.
- Requests lists each line at or below minimum and all lines with unfilled requests. Open is the quantity still requested. Needed is the additional shortfall to target after open quantities. A second request for the same line must wait until the first is resolved. The system rejects overdelivery and negative stock.
- A count can differ from expected stock. Check outstanding requests after a count and cancel surplus manually.
- The journal is replaced atomically after comparison with the loaded record. A detected stale edit is refused. This is not a concurrent database. After any save error, close and inspect a backup before continuing. A missing journal starts the fixed sample catalogue. A malformed journal blocks startup. The check digit is for accidental errors only. Use fictional data. No accounts, approval authority, immutable audit log, timestamps, supplier integration or fleet sync. The eight-item catalogue and its order are fixed. Export and archive before the 2,000-entry limit.

## How to evaluate against existing tools
Give two operators the same sample balances, one partial delivery, one disputed count and a restart. Time each operator in both systems, reversing the order for the second operator. Record wrong balances, duplicate requests, missed lines, time to explain a discrepancy and help requests. Require matching final quantities and a complete handover report before comparing time. Repeat with a larger editable catalogue before making any performance or market claim.
