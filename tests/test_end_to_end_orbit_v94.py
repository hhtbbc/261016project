"""Tests for V94's acquisition gates, without real HTTP or any forward pass."""
from types import SimpleNamespace
from unittest import TestCase, main
from urllib.parse import parse_qs, urlsplit

from fourcastden.multidate import BoundedRemoteZip
from run_end_to_end_orbit_v94 import NAMES, match_member
from analyze_end_to_end_orbit_v94 import verify_ranges


class Response:
    def __init__(self, status, content_range, body=b''):
        self.status=status
        self.headers={'Content-Range':content_range}
        self.body=body
        self.calls=0

    def __enter__(self):
        return self

    def __exit__(self,*args):
        return False

    def read(self, size):
        self.calls+=1
        return self.body[:size]


class V94Gates(TestCase):
    def test_exact_hour_allowlist(self):
        self.assertEqual(NAMES,tuple(f'2023_03_23_{h:02d}0000.npz' for h in range(4,14)))

    def test_reject_http_200_without_body(self):
        response=Response(200,None)
        remote=BoundedRemoteZip('https://example.invalid/file',10,opener=lambda *a,**k:response)
        with self.assertRaisesRegex(ValueError,'206'):
            remote.read(4)
        self.assertEqual((response.calls,remote.total),(0,0))

    def test_reject_wrong_content_range_without_body(self):
        response=Response(206,'bytes 1-4/10')
        remote=BoundedRemoteZip('https://example.invalid/file',10,opener=lambda *a,**k:response)
        with self.assertRaisesRegex(ValueError,'Content-Range'):
            remote.read(4)
        self.assertEqual(response.calls,0)

    def test_budget_reserved_before_request(self):
        remote=BoundedRemoteZip('https://example.invalid/file',10,limit=4,
                                opener=lambda *a,**k:self.fail('network attempted'))
        with self.assertRaisesRegex(ValueError,'budget'):
            remote.read(4)

    def test_range_and_identity(self):
        response=Response(206,'bytes 0-3/18149758909',b'data')

        def opener(request, timeout):
            self.assertEqual(request.get_header('Range'),'bytes=0-3')
            self.assertEqual(parse_qs(urlsplit(request.full_url).query)['range_end'],['3'])
            return response

        remote=BoundedRemoteZip('https://example.invalid/file',18149758909,limit=5,opener=opener)
        self.assertEqual(remote.read(4),b'data')
        verify_ranges(dict(requests=remote.requests,reserved_bytes=remote.reserved,bytes_read=remote.total))
        member=SimpleNamespace(filename=NAMES[0],file_size=7,compress_size=6,CRC=5,compress_type=8)
        expected=dict(name=NAMES[0],bytes=7,compressed=6,crc=5,method=8)
        match_member(member,expected)
        with self.assertRaisesRegex(ValueError,'directory'):
            match_member(member,dict(expected,crc=4))


if __name__=='__main__':
    main(verbosity=2)
