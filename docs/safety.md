---
title: Safety
section: Guides
description: What Mothlamp will not do, and how it treats passwords.
---
- **Orders and payments:** it stops buttons and requests that look like ordering or paying.
- **Deleting:** it stops these too, unless you ask, as in "delete the note and check that it is gone".
- **Other websites:** it does not act on them. If your site redirects to one, it comes back.

<div class="note" markdown="1">
This is not a guarantee

It recognises orders and deletions by their names and addresses, so an unusually named one can get through. Use a
test site or a test account when a mistake would matter.
</div>

## Passwords

Write a password as `password secret123`. Reports, saved tests and history show `[password]` instead. Screenshots
show whatever the page shows.

Running a saved test again asks for the password, or reads `MOTHLAMP_PASSWORD`. A second password is
`MOTHLAMP_PASSWORD_2`.

## What leaves your computer

Page text and what you type as a test are sent to Claude. Screenshots are not. Reports, history and notes stay on
your computer.

## Report a security problem

Report it [privately](https://github.com/CharleyRutledge/mothlamp/security), not in a public issue.
