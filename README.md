# slowlog

Reads a MySQL slow query log and tells you which queries are actually costing
you time, grouped by shape rather than by literal. No dependencies, no agent,
one file.

pt-query-digest does this properly. This exists because installing percona
toolkit on a box to answer one question felt like a lot.

```
$ slowlog.py --top 5 /var/log/mysql/mysql-slow.log
   11.20s      1 calls     1904221 rows  SELECT c.name, COUNT(i.id) FROM customers c JOIN invoices i ...
    8.51s      2 calls      479022 rows  SELECT * FROM invoices WHERE paid_at IS NULL AND due_on < ? ...
```

`-v` prints one real query per group, which is what you paste into `EXPLAIN`.

```sh
slowlog.py --since 2026-05-01 -v /var/log/mysql/mysql-slow.log
zcat mysql-slow.log.2.gz | slowlog.py --top 20
```

Rotated logs work the same way. It reads stdin when you give it no file.
