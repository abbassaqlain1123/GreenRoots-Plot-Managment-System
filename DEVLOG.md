# Development Log

Write a few lines at the end of each coding day. Record any bug you hit, even a small one.
This log is evidence for the "Testing" and "Implementation" sections of the report.

## Day 1 – 4 December 2026

**Goal:** Basic records for sites, plots and plot holders (Pass level).

**What I built**
- Classes: Person, SiteManager, PlotHolder, StandardMember, ConcessionaryMember, Plot, AllotmentSite
- AllotmentSystem with add / view / update / remove for sites, plots and plot holders
- Input validation and custom exceptions
- Text menu and sample data
- Unit tests (tests/test_day1.py)

**Design decisions**
- Dictionaries keyed by ID, so records can be found quickly.
- A set for facilities, so the same facility can't be added twice.
- PlotHolder is a parent class, with StandardMember and ConcessionaryMember as child classes (inheritance and polymorphism).
- A site owns its plots, so removing a site also removes its plots (composition).

**Problems / bugs found and how I fixed them**

| Problem | Cause | Fix | Commit |
|---|---|---|---|
|  |  |  |  |

**Next:** Day 2 – plot allocation.
