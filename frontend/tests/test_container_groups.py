import unittest

from containers.grouping import group_containers


class TestContainerGroups(unittest.TestCase):
    def test_group_containers_ShouldSeparateReadyAttentionExitedAndOtherContainers(self):
        needs_attention = {
            "name": "ambiguous",
            "status": "running",
            "web_port_source": "ambiguous",
            "published_port": None,
        }
        web_ready = {
            "name": "ready",
            "status": "running",
            "web_port_source": "automatic",
            "published_port": "8080",
        }
        exited = {
            "name": "stopped",
            "status": "exited",
            "web_port_source": "automatic",
            "published_port": "8081",
        }
        other = {
            "name": "starting",
            "status": "restarting",
            "web_port_source": "unavailable",
            "published_port": None,
        }

        groups = group_containers([needs_attention, web_ready, exited, other])

        self.assertEqual(groups["needs_attention"], [needs_attention])
        self.assertEqual(groups["web_ready"], [web_ready])
        self.assertEqual(groups["exited"], [exited])
        self.assertEqual(groups["other"], [other])


if __name__ == "__main__":
    unittest.main()
