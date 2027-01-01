# Examples

Two invented households. Run from the repository folder after `pip install -e .`.

**A Glasgow family (Scotland), on Universal Credit, two children:**

```bash
civicbridge navigate --nation scotland --age 34 --couple --child 3 --child 9 --benefit universal_credit \
  --weekly-income 380 --savings 1200 --checklist out/glasgow_checklist.md
```

Expected: Scottish Child Payment likely (about £2,933 a year for the two children) and Universal Credit likely,
with the checklist of evidence to bring written to `out/glasgow_checklist.md`.

**A household in Faisalabad, described in Roman Urdu:**

```bash
civicbridge navigate --text "Pakistan, umar 45, 3 bachay, aamdani kam hai, CNIC hai" --lang ur-roman
```

Expected: Benazir Kafaalat (BISP) likely, the Sehat Card likely, and zakat support to check.

Every result says "a person should confirm"; the tool never refuses anyone.
