---
title: Overview
section: Get started
description: Say what to check in plain English. Claude drives a real browser, checks the result and saves a test you can rerun.
heading: Test any website in plain English
---
Say what to check in plain English. Claude drives a real browser, tells you whether it worked, and saves the
steps as a test you can run again without Claude.
{: .lead}

<figure>
<img src="{{ site.baseurl }}/images/demo.gif" width="1200" height="560" alt="Mothlamp adds a lantern to a basket, changes the quantity to 3, and finds that the total still shows the price of one">
<figcaption>The steps, result, time and cost are from a real run on the example shop. The pictures were taken again for clarity, and the red box was added.</figcaption>
</figure>

<div class="cards">
<div class="card"><h3>One check</h3><p>Describe it in a sentence and watch the browser carry it out.</p></div>
<div class="card"><h3>Everything</h3><p>It explores the site, plans the checks, runs them and tests the API calls it saw.</p></div>
<div class="card"><h3>Honest results</h3><p>Passed, failed, or could not check. Every step has a screenshot.</p></div>
<div class="card"><h3>Free to rerun</h3><p>Each check becomes a Playwright test that needs no AI.</p></div>
</div>

## Install it

On macOS, Linux or WSL:

```bash
curl -fsSL https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.sh | bash
```

On Windows:

```powershell
irm https://raw.githubusercontent.com/CharleyRutledge/mothlamp/main/install.ps1 | iex
```

You also need an Anthropic API key. See [Install]({{ site.baseurl }}/install/) for the details.

## What it finds

The [example shop]({{ site.baseurl }}/shop/) has four bugs on purpose. Told only `everything`, Mothlamp ran 31 checks for about
$0.04 and found three of them. The fourth, the wrong basket total, took the one sentence shown above.

<div class="cards">
<a class="card" href="{{ site.baseurl }}/sample-report/"><h3>Open the full report</h3><p>All 31 checks, with the steps and screenshots of each.</p></a>
<a class="card" href="{{ site.baseurl }}/sample-report/one-check.html"><h3>Open the single check</h3><p>The basket check from the recording, step by step.</p></a>
</div>
