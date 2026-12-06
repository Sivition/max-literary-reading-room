import unittest
from copy import deepcopy
from unittest.mock import patch

import sync_publish as sync


POST = {"action": "publish", "author": "chekhov", "request_id": "test-sync-001", "text": "Синтетический тест", "book_id": 225}
PAIR = sync.PAIRS["chekhov"]


class SyncPublicationTest(unittest.TestCase):
    def setUp(self):
        self.ledger = {"version": 1, "requests": {}}
        self.snapshots = []

        def reserve(ledger, *unused):
            self.snapshots.append(deepcopy(ledger))
            return "sha-test"

        for name, stub in {
            "preflight_max": {"return_value": -501}, "preflight_telegram": {"return_value": -502},
            "max_api": {"return_value": {"messages": []}}, "save_ledger": {"side_effect": reserve},
            "send_max": {"return_value": {"message_id": "mid.42"}}, "send_telegram": {"return_value": {"message_id": 24}},
        }.items():
            patcher = patch.object(sync, name, **stub)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def publish(self, command=POST):
        return sync.publish(command, self.ledger, "sha-initial", PAIR)

    def test_platform_buttons_and_validation(self):
        values = sync.payloads(sync.validate(POST), PAIR)
        self.assertEqual(values["max"]["text"], values["telegram"]["text"])
        self.assertEqual(values["max"]["attachments"][0]["payload"]["buttons"][0][0]["payload"], "book_225")
        self.assertEqual(values["telegram"]["reply_markup"]["inline_keyboard"][0][0]["url"],
                         "https://t.me/ChehovReadingRoomBot?startapp=book_225")
        for change in ({"author": "wells"}, {"book_id": True}, {"book_id": 9999}, {"text": " "}):
            with self.assertRaises(sync.CommandError):
                sync.validate({**POST, **change})

    def test_both_channels_checked_before_any_post(self):
        self.preflight_telegram.side_effect = sync.CommandError("Missing Telegram secret")
        self.assertEqual(self.publish()["status"], "blocked")
        self.preflight_max.assert_called_once()
        self.send_max.assert_not_called()
        self.send_telegram.assert_not_called()
        self.save_ledger.assert_not_called()

    def test_receipts_and_no_duplicates(self):
        result = self.publish()
        self.assertEqual(result["status"], "published")
        rid = POST["request_id"]
        self.assertEqual([x["requests"][rid]["delivery"]["max"]["state"] for x in self.snapshots],
                         ["uncertain", "sent", "sent", "sent"])
        self.assertEqual(self.publish(), result)
        self.send_max.assert_called_once()
        self.send_telegram.assert_called_once()
        with self.assertRaises(sync.CommandError):
            self.publish({**POST, "request_id": "duplicate-001"})
        with self.assertRaises(sync.CommandError):
            self.publish({**POST, "text": "Different text"})

    def test_history_duplicate_blocks_both(self):
        self.max_api.return_value = {"messages": [{"body": {"text": POST["text"]}}]}
        with self.assertRaises(sync.CommandError):
            self.publish()
        self.send_max.assert_not_called()
        self.send_telegram.assert_not_called()

    def test_resume_only_waiting_platform(self):
        self.ledger["requests"][POST["request_id"]] = {
            "author": POST["author"], "text_sha256": sync.digest(POST["text"]), "book_id": POST["book_id"],
            "delivery": {"max": {"state": "sent", "message_id": "mid.42"}, "telegram": {"state": "waiting"}},
        }
        self.assertEqual(self.publish()["status"], "published")
        self.send_max.assert_not_called()
        self.send_telegram.assert_called_once()

    def test_uncertain_send_requires_reconciliation(self):
        self.send_telegram.side_effect = TimeoutError
        result = self.publish()
        self.assertEqual(result["delivery"]["max"]["state"], "sent")
        self.assertEqual(result["delivery"]["telegram"]["state"], "uncertain")
        with self.assertRaises(sync.CommandError):
            self.publish()
        self.send_max.assert_called_once()
        self.send_telegram.assert_called_once()

    def test_journal_permission_failure_prevents_publication(self):
        self.save_ledger.side_effect = sync.CommandError("No GitHub write access")
        with self.assertRaises(sync.CommandError):
            self.publish()
        self.send_max.assert_not_called()
        self.send_telegram.assert_not_called()


if __name__ == "__main__":
    unittest.main()
