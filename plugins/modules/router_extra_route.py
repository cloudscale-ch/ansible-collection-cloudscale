#!/usr/bin/python
# -*- coding: utf-8 -*-
#
# Copyright: (c) 2026, cloudscale.ch AG
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type


DOCUMENTATION = '''
---
module: router_extra_route
short_description: Manages router extra routes on the cloudscale.ch IaaS service
description:
  - Create and remove extra static routes on an existing router.
  - Extra routes can only be added after the router has an interface on the
    network that contains the next_hop IP address.
  - To create a route, specify I(destination) and I(next_hop).
  - To delete a route, specify its I(uuid).
author:
  - Lukas von Allmen (@lukas-hiube)
version_added: "2.9.0"
options:
  router:
    description:
      - UUID of the router to attach the extra route to.
    type: str
    required: true
  destination:
    description:
      - The destination network in normalized/uncompressed CIDR notation.
      - Required when I(state=present).
    type: str
  next_hop:
    description:
      - The normalized/uncompressed next hop IP address for traffic to the destination network.
      - Required when I(state=present).
    type: str
  uuid:
    description:
      - UUID of the extra route.
      - Required when I(state=absent).
    type: str
  state:
    description:
      - State of the extra route.
    choices: [ present, absent ]
    default: present
    type: str
extends_documentation_fragment: cloudscale_ch.cloud.api_parameters
'''

EXAMPLES = '''
---
- name: Ensure router exists
  cloudscale_ch.cloud.router:
    name: "{{ resource_prefix }}-router"
    zone: "{{ cloudscale_zone }}"
    internet_gateway: false
  register: router

- name: Attach a network interface with a specific IP address
  cloudscale_ch.cloud.interface:
    router: '{{ router.uuid }}'
    network: '{{ network.uuid }}'
    addresses:
      - subnet: '{{ subnet.uuid }}'
        address: '10.10.20.1'
    api_token: xxxxxx

- name: Add a default route through a private next hop
  cloudscale_ch.cloud.router_extra_route:
    router: '{{ router.uuid }}'
    destination: '0.0.0.0/0'
    next_hop: '10.10.20.1'
    api_token: xxxxxx

- name: Remove a route by its UUID
  cloudscale_ch.cloud.router_extra_route:
    router: '{{ router.uuid }}'
    uuid: '6a93aef2-16ca-452c-adbc-a476a911923c'
    state: absent
    api_token: xxxxxx
'''

RETURN = '''
---
href:
  description: API URL to get details about this extra route.
  returned: success when not state == absent
  type: str
  sample: https://api.cloudscale.ch/v1/routers/7c36ecaf-a326-46d3-b7f1-e6aaa4e00acc/extra-routes/6a93aef2-16ca-452c-adbc-a476a911923c
uuid:
  description: The unique identifier for the extra route.
  returned: success when not state == absent
  type: str
  sample: 6a93aef2-16ca-452c-adbc-a476a911923c
destination:
  description: The destination network in CIDR notation.
  returned: success when not state == absent
  type: str
  sample: 0.0.0.0/0
next_hop:
  description: The next hop IP address.
  returned: success when not state == absent
  type: str
  sample: 10.10.20.1
state:
  description: State of the extra route.
  returned: success
  type: str
  sample: present
'''

from copy import deepcopy

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.api import (
    AnsibleCloudscaleBase,
    cloudscale_argument_spec,
)


class AnsibleCloudscaleRouterExtraRoute(AnsibleCloudscaleBase):

    def __init__(self, module):
        super(AnsibleCloudscaleRouterExtraRoute, self).__init__(
            module,
            resource_name='routers/%s/extra-routes' % module.params['router'],
            resource_create_param_keys=[
                'destination',
                'next_hop',
            ],
            resource_update_param_keys=[],
        )

    def init_resource(self):
        return {
            'state': 'absent',
            'uuid': self._module.params.get('uuid'),
            'destination': self._module.params.get('destination'),
            'next_hop': self._module.params.get('next_hop'),
        }

    def query(self):
        self._resource_data = self.init_resource()

        # Extra routes are embedded in the router response rather than
        # exposed as a standalone list endpoint.
        router = self._get('routers/%s' % self._module.params['router'])
        extra_routes = (router or {}).get('extra_routes') or []

        uuid = self._module.params.get('uuid')
        if uuid is not None:
            matching = [r for r in extra_routes if r.get('uuid') == uuid]
            if len(matching) == 1:
                self._resource_data = matching[0]
                self._resource_data['state'] = 'present'
        else:
            want_key = (
                self._module.params.get('destination'),
                self._module.params.get('next_hop'),
            )
            matching = [
                r for r in extra_routes
                if (r.get('destination'), r.get('next_hop')) == want_key
            ]

            if len(matching) > 1:
                self._module.fail_json(
                    msg="More than one extra route with destination '%s' and "
                        "next_hop '%s' exists on router %s. Please contact support." % (
                            want_key[0],
                            want_key[1],
                            self._module.params['router'],
                        )
                )
            elif len(matching) == 1:
                self._resource_data = matching[0]
                self._resource_data['state'] = 'present'

        return self.pre_transform(self._resource_data)

    def update(self, resource):
        # The router extra route API has no update endpoint.
        # Any change to a create parameter requires delete+recreate.
        if self.has_differences(resource):
            self._module.fail_json(
                msg="Updating a router extra route is not supported. "
                    "Use state=absent followed by state=present to recreate.",
            )
        return resource


def main():
    argument_spec = cloudscale_argument_spec()
    argument_spec.update(dict(
        router=dict(type='str', required=True),
        uuid=dict(type='str'),
        destination=dict(type='str'),
        next_hop=dict(type='str'),
        state=dict(default='present', choices=['absent', 'present']),
    ))

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ('state', 'present', ('destination', 'next_hop')),
            ('state', 'absent', ('uuid',)),
        ],
        required_together=[
            ('destination', 'next_hop'),
        ],
        mutually_exclusive=[
            ('uuid', 'destination'),
            ('uuid', 'next_hop'),
        ],
        supports_check_mode=True,
    )

    cloudscale_router_extra_route = AnsibleCloudscaleRouterExtraRoute(module)

    if module.params['state'] == 'absent':
        result = cloudscale_router_extra_route.absent()
    else:
        result = cloudscale_router_extra_route.present()
    module.exit_json(**result)


if __name__ == '__main__':
    main()
