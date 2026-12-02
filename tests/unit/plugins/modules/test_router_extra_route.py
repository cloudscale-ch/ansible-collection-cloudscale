# -*- coding: utf-8 -*-
# Copyright: (c) 2026, cloudscale.ch AG
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import pytest
from unittest.mock import MagicMock

from ansible_collections.cloudscale_ch.cloud.tests.unit.utils import FailJson
from ansible_collections.cloudscale_ch.cloud.plugins.modules.router_extra_route import (
    AnsibleCloudscaleRouterExtraRoute,
)

API_URL = 'https://api.cloudscale.ch/v1'

ROUTER_UUID = "797a992a-a366-47b9-a233-963c9dab97f1"
ROUTE_A_UUID = "57305bff-d686-4355-84cf-d73b1f1e280b"
ROUTE_B_UUID = "cc2d35d3-796b-48de-a314-a51a23bb3bfd"

ROUTE_A = {
    'uuid': ROUTE_A_UUID,
    'href': f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_A_UUID}',
    'destination': '192.168.0.0/16',
    'next_hop': '10.10.20.1',
}

ROUTE_B = {
    'uuid': ROUTE_B_UUID,
    'href': f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_B_UUID}',
    'destination': '10.0.0.0/8',
    'next_hop': '10.10.20.1',
}


def _make_route(params=None, check_mode=False):
    """Build a module mock and return the class instance."""
    module = MagicMock()
    base = {
        'api_url': API_URL,
        'api_token': 'token',
        'api_timeout': 45,
    }
    base.update(params or {})
    module.params = base
    module.check_mode = check_mode

    def _fail_json(**kwargs):
        raise FailJson(**kwargs)

    module.fail_json.side_effect = _fail_json
    return AnsibleCloudscaleRouterExtraRoute(module)


class TestPresent:

    def test_create_route(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'destination': '192.168.0.0/16',
            'next_hop': '10.10.20.1',
        })
        obj._get = MagicMock(return_value={'extra_routes': []})
        obj._post = MagicMock(return_value=ROUTE_A)

        result = obj.present()

        assert result['changed'] is True
        obj._post.assert_called_once_with(
            f'routers/{ROUTER_UUID}/extra-routes',
            {'destination': '192.168.0.0/16', 'next_hop': '10.10.20.1'},
        )

    def test_create_idempotency(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'destination': '192.168.0.0/16',
            'next_hop': '10.10.20.1',
        })
        obj._get = MagicMock(return_value={'extra_routes': [ROUTE_A]})
        obj._post = MagicMock()

        result = obj.present()

        assert result['changed'] is False
        obj._post.assert_not_called()

    def test_create_check_mode(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'destination': '192.168.0.0/16',
            'next_hop': '10.10.20.1',
        }, check_mode=True)
        obj._get = MagicMock(return_value={'extra_routes': []})
        obj._post = MagicMock()

        result = obj.present()

        assert result['changed'] is True
        obj._post.assert_not_called()

    def test_ambiguous_match_fails(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'destination': '192.168.0.0/16',
            'next_hop': '10.10.20.1',
        })
        obj._get = MagicMock(return_value={'extra_routes': [ROUTE_A, ROUTE_A.copy()]})

        with pytest.raises(FailJson) as exc:
            obj.present()

        assert "More than one extra route" in exc.value.kwargs['msg']


class TestAbsent:

    def test_delete_by_uuid(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'uuid': ROUTE_A_UUID,
            'href': f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_A_UUID}',
            'state': 'absent',
        })
        obj._get = MagicMock(return_value={'extra_routes': [ROUTE_A]})
        obj._delete = MagicMock()

        result = obj.absent()

        assert result['changed'] is True
        obj._delete.assert_called_once_with(
            f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_A_UUID}'
        )

    def test_absent_idempotency(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'uuid': ROUTE_A_UUID,
            'href': f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_A_UUID}',
            'state': 'absent',
        })
        obj._get = MagicMock(return_value=None)
        obj._delete = MagicMock()

        result = obj.absent()

        assert result['changed'] is False
        obj._delete.assert_not_called()

    def test_delete_check_mode(self):
        obj = _make_route(params={
            'router': ROUTER_UUID,
            'uuid': ROUTE_A_UUID,
            'href': f'{API_URL}/routers/{ROUTER_UUID}/extra-routes/{ROUTE_A_UUID}',
            'state': 'absent',
        }, check_mode=True)
        obj._get = MagicMock(return_value={'extra_routes': [ROUTE_A]})
        obj._delete = MagicMock()

        result = obj.absent()

        assert result['changed'] is True
        obj._delete.assert_not_called()
