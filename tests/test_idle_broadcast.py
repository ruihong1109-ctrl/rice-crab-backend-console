import unittest
from unittest.mock import AsyncMock, Mock, patch

from app import main


class EndTick(Exception):
    pass


class IdleBroadcastTest(unittest.IsolatedAsyncioTestCase):
    async def tick(self, clients):
        store = Mock(ws_clients=clients, plots={'plot': Mock(plot_id='plot')})
        sleep = AsyncMock(side_effect=[None, EndTick()])
        with patch.object(main, 'store', store), patch.object(main.asyncio, 'sleep', sleep), \
                patch.object(main, 'evolve_plot'), patch.object(main, 'recompute_plot_state'), \
                patch.object(main, 'sync_devices_from_plot'), patch.object(main, 'maybe_emit_alarm') as alarms, \
                patch.object(main, 'broadcast') as send:
            with self.assertRaises(EndTick):
                await main.simulation_loop()
        store.append_history.assert_called_once_with(store.plots['plot'])
        alarms.assert_awaited_once_with(store.plots['plot'])
        return store, send

    async def test_idle_still_records_history_and_checks_alarms(self):
        store, send = await self.tick(set())
        store.build_plot_payload.assert_not_called()
        store.summary.assert_not_called()
        send.assert_not_awaited()

    async def test_connected_still_receives_updates(self):
        store, send = await self.tick({object()})
        store.build_plot_payload.assert_called_once_with('plot')
        store.summary.assert_called_once()
        self.assertEqual([c.args[0] for c in send.await_args_list],
                         ['plot_update', 'summary_update'])
