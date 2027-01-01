import pytest
from requests import Response

from ptsites.base.entry import SignInEntry
from ptsites.trackers.hdwing import MainClass


@pytest.mark.parametrize('state', ['unsigned', 'signed', 'missing_csrf'])
def test_hdwing_attendance_workflow(monkeypatch, state):
    tracker = MainClass()
    entry = SignInEntry(title='HDWING', site_name='hdwing', site_config='PHPSESSID=old; uid=42; auth=test', result='')
    tracker.sign_in_build_entry(entry, {})
    assert entry['cookie'] == 'uid=42; auth=test'
    assert tracker.reseed_build_schema() == {'hdwing': {'type': 'string'}}

    torrents_url = tracker.URL + 'torrents.php'
    attendance_url = tracker.URL + 'plugin_sign-in.php?cmd=signin'
    page = {
        'unsigned': '<meta name="x-csrf" content="fixture-csrf">',
        'signed': '<a class="label label-default" href="#">已签到</a>',
        'missing_csrf': '<html></html>',
    }[state]
    success = '{"state":"success","signindays":7,"integral":17}'
    calls = []

    def request(entry, method, url, **kwargs):
        calls.append((method, url, kwargs))
        response = Response()
        response.url = url
        response.status_code = 200
        response._content = (page if method == 'get' else success).encode()
        return response

    monkeypatch.setattr(tracker, 'request', request)

    tracker.sign_in(entry, {})

    expected = [('get', torrents_url, {})]
    if state == 'unsigned':
        expected.append(('post', attendance_url, {'data': {'csrf': 'fixture-csrf'}}))
        assert entry['result'] == success
    if state == 'signed':
        assert entry['result'] == '已签到'
    assert calls == expected
    assert entry['base_content'] == page
    assert entry.failed == (state == 'missing_csrf')


@pytest.mark.parametrize(
    ('bar_html', 'table_html', 'expected_seeding', 'expected_leeching'),
    [
        (
            '<div class="userinfo">客户端 [清理]：1 (<i></i> 5 <i></i> 2)</div>',
            '<div id="site_content"><table class="normal_tab"><tr><td>当前做种 [显示/隐藏]</td></tr><tr><td>当前下载 [显示/隐藏]</td></tr></table></div>',
            '5',
            '2',
        ),
        (
            '<div class="userinfo">欢迎</div>',
            '<div id="site_content"><table class="normal_tab"><tr><td>当前做种（12个种子）</td></tr><tr><td>当前下载（3个种子）</td></tr></table></div>',
            '12',
            '3',
        ),
    ],
)
def test_hdwing_details_seeding_and_leeching(monkeypatch, bar_html, table_html, expected_seeding, expected_leeching):
    tracker = MainClass()
    entry = SignInEntry(
        title='HDWING',
        url=tracker.URL,
        site_name='hdwing',
        site_config='uid=42',
        base_content='<a href="userdetails.php?id=99">user</a>',
    )
    details_page = (
        f'<html><body>{bar_html}'
        '<div id="site_content"><table class="normal_tab">'
        '<tr><td>加入日期</td><td>2024-01-01</td></tr>'
        '<tr><td>上传量: 1.5 TB 下载量: 500 GB 分享率: 3.00</td></tr>'
        '<tr><td>魔力值</td><td>1234.5</td></tr>'
        + table_html.split('<table class="normal_tab">', 1)[1]
        + '</body></html>'
    )

    def request(entry, method, url, **kwargs):
        response = Response()
        response.url = url
        response.status_code = 200
        response._content = details_page.encode()
        return response

    monkeypatch.setattr(tracker, 'request', request)
    tracker.get_details(entry, {})
    assert not entry.failed
    assert entry['details']['seeding'] == expected_seeding
    assert entry['details']['leeching'] == expected_leeching

