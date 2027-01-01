import pytest
from requests import Response

from ptsites.base.entry import SignInEntry
from ptsites.executor import get_site_class


@pytest.mark.parametrize(('site', 'host'), [
    ('lemonhd', 'lemonhd.net'),
    ('gamegamept', 'www.gamegamept.com'),
    ('sunnypt', 'sunnypt.top'),
    ('ilolicon', 'share.ilolicon.com'),
    ('ptvicomo', 'ptvicomo.net'),
    ('pandapt', 'pandapt.net'),
    ('tu88', 'pt.tu88.men'),
])
@pytest.mark.parametrize(('body', 'failed'), [
    ('这是您的第12次签到，已连续签到3天，本次签到获得10魔力值。', False),
    ('您今天已经签到过了，请勿重复刷新。', False),
    ('<html>Please log in</html>', True),
])
def test_attendance_sites(monkeypatch, site, host, body, failed):
    tracker = get_site_class(site)()
    assert tracker.sign_in_build_schema() == {site: {'type': 'string'}}
    entry = SignInEntry(title=site, site_name=site, site_config='test=fixture', result='')
    tracker.sign_in_build_entry(entry, {})
    calls = []

    def request(entry, method, url, **kwargs):
        calls.append((method, url))
        response = Response()
        response.url = url
        response.status_code = 200
        response._content = body.encode()
        return response

    monkeypatch.setattr(tracker, 'request', request)
    tracker.sign_in(entry, {})
    assert calls == [('get', f'https://{host}/attendance.php')]
    assert entry.failed == failed
