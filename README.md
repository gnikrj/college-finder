# College finder

**Use it: https://jeffreyrking.com/work/college-finder/**

Finish one sentence about what you need and see which US colleges fit. No rankings: a college's admission rate
never moves it up or down unless you ask for that.

Data: US Department of Education, [College Scorecard](https://collegescorecard.ed.gov/data/), updated November 2, 2026.

## How it works

The list shows four plain numbers: full tuition and fees before any aid, the share of freshmen who got financial aid, the
share who graduated within six years, and the share of applicants admitted, with how many applied. Details break out room and board, books and other costs,
what families paid after aid by income, and pay after college. Rates from fewer than 100 students sort after the rest.

Community colleges get their own yardstick: of everyone who started, part-time students included, the share who earned
a credential within eight years and the share who had moved to another college. Tuition for them is the state resident price.

Financial aid shares come from the final 2022-23 federal student financial aid survey (IPEDS) and cover first-time, full-time
students.

Pick a city to see straight-line miles, sort by closest, or look within 50, 150 or 300 miles, across state lines.

A list can be emailed, copied or printed. Email opens a draft in the reader's own app; the page sends nothing.

`src/test_page.py` checks the numbers against the raw files. `src/test_use.mjs` uses the page by keyboard and at phone
widths. Community colleges with fewer than 200 students behind their rate are marked "small group."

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
