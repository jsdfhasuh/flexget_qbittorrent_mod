import pytest
from requests import Response

from ptsites.base.entry import SignInEntry
from ptsites.trackers import avistaz, exoticaz, wintersakura


@pytest.mark.parametrize('module,site_name', [(avistaz, 'avistaz'), (exoticaz, 'exoticaz')])
def test_avistaz_multiline_ratio_bar_details(monkeypatch, module, site_name):
    tracker = module.MainClass()
    entry = SignInEntry(
        title=site_name,
        url=tracker.URL,
        site_name=site_name,
        site_config='session=fixture',
        base_content='<a href="/profile/demo-user">Profile</a>',
    )
    profile_html = (
        '<html><body>'
        '<div class="ratio-bar">'
        'demo-user Member 1.50 TB 500.00 GB 3.00\n'
        'Seeding:\n                5\n'
        'Leeching:\n                1\n'
        'Bonus:\n                12,345.67\n'
        'Hit & Run:\n                0\n'
        '</div>'
        '<div id="content-area">Joined January 1, 2024</div>'
        '</body></html>'
    )

    def request(entry, method, url, **kwargs):
        response = Response()
        response.url = url
        response.status_code = 200
        response._content = profile_html.encode()
        return response

    monkeypatch.setattr(tracker, 'request', request)
    tracker.get_details(entry, {})
    assert not entry.failed
    assert entry['details']['points'] == '12345.67'
    assert entry['details']['seeding'] == '5'
    assert entry['details']['leeching'] == '1'
    assert entry['details']['hr'] == '0'


def test_wintersakura_default_nexusphp_table_details(monkeypatch):
    tracker = wintersakura.MainClass()
    entry = SignInEntry(
        title='wintersakura',
        url=tracker.URL,
        site_name='wintersakura',
        site_config='c_secure_pass=fixture',
        base_content='<a href="userdetails.php?id=7">user</a>',
    )
    details_html = (
        '<html><body>'
        '<div id="info_block">当前活动: 4 0</div>'
        '<div id="outer"><table class="main">'
        '<tr><td>加入日期</td><td>2024-01-01</td></tr>'
        '<tr><td>上传量 2.00 TB 下载量 1.00 TB 分享率 2.00</td></tr>'
        '<tr><td>做种积分</td><td>9,876.5</td></tr>'
        '<tr><td>H&R</td><td>0</td></tr>'
        '</table></div>'
        '</body></html>'
    )

    def request(entry, method, url, **kwargs):
        response = Response()
        response.url = url
        response.status_code = 200
        response._content = details_html.encode()
        return response

    monkeypatch.setattr(tracker, 'request', request)
    tracker.get_details(entry, {})
    assert not entry.failed
    assert entry['details']['points'] == '9876.5'
    assert entry['details']['seeding'] == '4'
    assert entry['details']['leeching'] == '0'
