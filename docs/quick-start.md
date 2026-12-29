---
title: Quick start
section: Get started
description: Run your first check on the example shop.
---
## Run your first check

Try the example shop, which has bugs on purpose:

```bash
mothlamp run https://charleyrutledge.github.io/mothlamp/shop/ "add a Storm Lantern to the basket, change its quantity to 3 and check that the total is right" --show
```

`--show` lets you watch the browser. The check should fail, because the total ignores the quantity.

## Test your own site

Start Mothlamp, give it an address, then type what to test:

```bash
mothlamp
```

```text
> log in as jane with password secret123 and check that the dashboard is shown
> everything, log in as jane with password secret123
```

Say what to do and what should be true afterwards. "Check that the total is right" works, but "check that the total
is 72.00" leaves less to judge.

## Run it again for free

Type `r` to repeat the last test from its saved steps. It does not use Claude, so it costs nothing.

<div class="note" markdown="1">
Page text is sent to Claude

Test only sites you are allowed to test, and use a test account where you can.
</div>
