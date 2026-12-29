---
title: Reports and files
section: Reference
description: The files Mothlamp writes after a check.
---
## After one check

| File | What is in it |
|---|---|
| `report.html` | The verdict, cost and a screenshot of every step |
| `test_scenario.py` | A Playwright test that repeats the steps |
| `recording.gif` | The screenshots as a slow recording |

The basket check on the example shop became this test:

```python
def test_scenario(page: Page) -> None:
    page.goto("http://localhost:8000/shop/")
    page.get_by_role("button", name="Add Storm Lantern to basket", exact=True).first.click()
    page.get_by_role("link", name="Basket (1)", exact=True).first.click()
    page.get_by_label("Quantity of Storm Lantern", exact=True).first.fill("3")
    page.keyboard.press("Tab")
    expect(page.get_by_text("Total: £72.00").filter(visible=True).first).to_be_visible()
```

It is shortened a little here. The [full version]({{ site.baseurl }}/sample-report/one-check.html) is at the end of its report.

## After testing everything

You also get one summary report, a list of the API calls in `apis.json`, and `test_api.py`, which checks that they
answer. The summary shows the last screen of every check that did not pass. The results of the run before are kept in
`everything-previous`.

## What it costs

Claude Haiku does the work, and a simple check costs a fraction of a cent. `mothlamp history` shows the time and
estimated cost of your runs.
