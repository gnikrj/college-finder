# College finder

**Use it: https://jeffreyrking.com/work/college-finder/**

Finish one sentence about what you need and see which US colleges fit. No rankings: a college's admission rate
never moves it up or down unless you ask for that.

Data: US Department of Education, [College Scorecard](https://collegescorecard.ed.gov/data/), updated November 2, 2026.

## The one idea worth explaining

Raw graduation rates mostly reward colleges for who they admit. So each college is also compared with the rate you'd
expect from its students (family income, test scores, age, part-time share, admission rate, size, public or private).
The estimate explains about 70% of the differences between colleges and is typically off by 6 points. The gap has
almost no link to how selective a college is (correlation 0.02, against -0.51 for the raw rate). It's a rough guide, not
proof that the college is the cause. Branch campuses aren't compared, because students who finish at another campus can
count as not finishing.

Community colleges get their own yardstick: of everyone who started, part-time students included, the share who earned
a credential within eight years and the share who had moved to another college. Prices for them are resident tuition,
because their reported average net prices vary too much to compare.

Grant and loan shares come from the final 2022-23 federal student financial aid survey (IPEDS) and cover first-time, full-time
students.

Pick a city to see straight-line miles, sort by closest, or look within 50, 150 or 300 miles, across state lines.

A list can be emailed, copied or printed. Email opens a draft in the reader's own app; the page sends nothing.

`src/test_page.py` checks the numbers against the raw files. `src/test_use.mjs` uses the page by keyboard and at phone
widths. Community colleges with fewer than 200 students behind their rate are marked "from a small group."

Nothing is hidden quietly, either. Bachelor's colleges that are left out are named by state, with the reason. Colleges that miss by one thing appear in a "close" list with the reason, and every
home-state college in the data shows up on one list or the other. A test checks that.

## Build

```
# download the two federal files into data/raw/ (links and steps are at the top of src/build_data.py)
python src/build_data.py    # data/colleges.json
python src/build_page.py    # index.html and site.html (uses the styles from github.com/gnikrj/gnikrj.github.io, cloned as ../site)
python src/test_page.py     # runs the page in headless Chrome and checks it against the raw files
node src/test_use.mjs       # keyboard and phone checks
```
