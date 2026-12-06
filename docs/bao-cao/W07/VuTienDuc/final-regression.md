# W07 - Final Integrated Regression

Author: Vũ Tiến Đức - 20233340

## Tested revision

27a36849ba628f807fd0833983906b31ce225505

## Results

### usertests-cpus1.log
```
COMMIT: 27a36849ba628f807fd0833983906b31ce225505
CPUS: 1
COMMAND: usertests -q
$ fsck: clean
DURATION: 38.5s
RESULT: PASS
```

### usertests-cpus4.log
```
COMMIT: 27a36849ba628f807fd0833983906b31ce225505
CPUS: 4
COMMAND: usertests -q
$ fsck: clean
DURATION: 39.1s
RESULT: PASS
```

### grind-cpus1.log
```
COMMIT: 27a36849ba628f807fd0833983906b31ce225505
CPUS: 1
COMMAND: grind
DURATION: 601.0s
$ fsck: clean
RESULT: PASS
```

### grind-cpus4.log
```
COMMIT: 27a36849ba628f807fd0833983906b31ce225505
CPUS: 4
COMMAND: grind
DURATION: 602.8s
$ fsck: clean
RESULT: PASS
```

## Conclusion

- All four regression tests passed.
- Both grind runs exceeded 600 seconds.
- No panic or inactivity timeout was detected.
- Filesystem verification passed.

Main revision 6eeca803cffc636fcb00d569be3839cb235a588b
contains only documentation and mailmap changes relative
to the tested revision.

The test results apply to the tested code revision.
Any subsequent executable code changes require revalidation.
