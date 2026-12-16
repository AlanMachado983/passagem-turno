import unittest
from datetime import date
from headcount_store import ler_headcount

class Connection:
    def __init__(self, rows=(), error=None):
        self.rows, self.error, self.closed, self.rolled_back = rows, error, False, False
    def cursor(self): return self
    def execute(self, sql, params):
        self.params = params
        if self.error: raise self.error
    def fetchall(self): return self.rows
    def close(self): self.closed = True
    def rollback(self): self.rolled_back = True

class HeadcountStoreTests(unittest.TestCase):
    def test_reads_effective_value_and_closes_connection(self):
        c=Connection([('CDA 02|C',date(2026,12,16),None,12,True)])
        self.assertEqual(ler_headcount(lambda:c,'CDA 02','C',date(2026,12,18)),12)
        self.assertEqual(c.params,('CDA 02|C',))
        self.assertTrue(c.closed)

    def test_missing_table_is_distinct_from_other_database_failures(self):
        class Missing(Exception): pgcode='42P01'
        c=Connection(error=Missing())
        self.assertIsNone(ler_headcount(lambda:c,'CDA 02','C',date(2026,12,18)))
        self.assertTrue(c.rolled_back and c.closed)
        c=Connection(error=RuntimeError('offline'))
        with self.assertRaises(RuntimeError):
            ler_headcount(lambda:c,'CDA 02','C',date(2026,12,18))
        self.assertTrue(c.closed)

class WriteConnection(Connection):
    def __init__(self, rows=(), fail_insert=False):
        super().__init__(rows)
        self.calls, self.committed, self.fail_insert = [], False, fail_insert
    def execute(self, sql, params=()):
        self.calls.append((sql,params))
        if self.fail_insert and sql.startswith('INSERT'):
            raise RuntimeError('write failed')
    def fetchone(self): return (42,)
    def commit(self): self.committed = True

class HeadcountWriteTests(unittest.TestCase):
    def test_serialized_write_records_author_and_commits(self):
        from headcount_store import gravar_headcount
        c=WriteConnection()
        self.assertEqual(gravar_headcount(lambda:c,'CDA 02','C',date(2026,12,16),12,'Alan','Validado'),42)
        self.assertTrue(c.calls[0][0].startswith('LOCK TABLE'))
        self.assertEqual(c.calls[-1][1][-2:],('Alan','Validado'))
        self.assertTrue(c.committed and c.closed)
        self.assertFalse(c.rolled_back)

    def test_overlap_and_failed_insert_roll_back_without_commit(self):
        from headcount_store import gravar_headcount
        for c in [WriteConnection([('CDA 02|C',date(2026,12,16),None,12,True)]),
                  WriteConnection(fail_insert=True)]:
            with self.assertRaises((ValueError,RuntimeError)):
                gravar_headcount(lambda:c,'CDA 02','C',date(2026,12,18),13,'Alan','Revisão')
            self.assertTrue(c.rolled_back and c.closed)
            self.assertFalse(c.committed)

class HeadcountListingTests(unittest.TestCase):
    def test_lists_only_requested_operation_and_closes_connection(self):
        from headcount_store import listar_headcounts
        c=Connection([(42,'CDA 02|C',date(2026,12,16),None,12,True,'Alan','Validado')])
        result=listar_headcounts(lambda:c,'CDA 02')
        self.assertEqual(c.params,('CDA 02',))
        self.assertEqual(result[0]['autor'],'Alan')
        self.assertEqual(result[0]['headcount'],12)
        self.assertTrue(c.closed)
