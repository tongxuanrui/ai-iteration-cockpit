import unittest

from matching import associate
from receipts import receive


class ReceiveTests(unittest.TestCase):
    def test_existing_registered_return(self):
        receipt = receive({}, {"R-100": "P-100"}, "P-100", "09:10")
        self.assertEqual(receipt["request_id"], "R-100")

    def test_unregistered_return_can_be_received(self):
        receipts = {}
        receipt = receive(receipts, {}, "P-101", "09:15")
        self.assertEqual(receipt, {"parcel": "P-101", "received_at": "09:15", "request_id": None})
        self.assertEqual(receipts, {"P-101": receipt})

    def test_a_second_scan_keeps_first_receipt(self):
        receipts = {}
        first = receive(receipts, {}, "P-101", "09:15")
        self.assertEqual(receive(receipts, {}, "P-101", "09:40"), first)
        self.assertEqual(len(receipts), 1)


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.receipt = {"parcel": "P-101", "received_at": "09:15", "request_id": None}
        self.receipts = {"P-101": dict(self.receipt)}
        self.requests = {"R-101": "P-101", "R-102": "P-102"}
        self.links = {}

    def match(self, parcel, request):
        return associate(self.receipts, self.requests, self.links, parcel, request)

    def test_match_preserves_original_receipt(self):
        self.assertEqual(self.match("P-101", "R-101"), "R-101")
        self.assertEqual(self.receipts["P-101"], self.receipt)
        self.assertEqual(self.links, {"P-101": "R-101"})

    def test_same_match_is_idempotent(self):
        self.match("P-101", "R-101")
        self.assertEqual(self.match("P-101", "R-101"), "R-101")
        self.assertEqual(self.links, {"P-101": "R-101"})

    def test_unknown_receipt_or_wrong_request_is_rejected(self):
        for parcel, request in (("P-102", "R-102"), ("P-101", "R-102"), ("P-101", "R-999")):
            with self.subTest(parcel=parcel, request=request):
                with self.assertRaises(ValueError):
                    self.match(parcel, request)
        self.assertEqual(self.links, {})
        self.assertEqual(self.receipts, {"P-101": self.receipt})

    def test_a_second_request_cannot_replace_the_first(self):
        self.match("P-101", "R-101")
        self.requests["R-103"] = "P-101"
        with self.assertRaises(ValueError):
            self.match("P-101", "R-103")
        self.assertEqual(self.links, {"P-101": "R-101"})

    def test_pre_registered_association_cannot_be_overwritten(self):
        self.receipts["P-101"]["request_id"] = "R-100"
        with self.assertRaises(ValueError):
            self.match("P-101", "R-101")
        self.assertEqual(self.links, {})
        self.assertEqual(self.receipts["P-101"]["request_id"], "R-100")


class FlowTests(unittest.TestCase):
    def test_parcel_first_then_request(self):
        receipts, requests, links = {}, {}, {}
        receive(receipts, requests, "P-101", "09:15")
        requests["R-101"] = "P-101"
        associate(receipts, requests, links, "P-101", "R-101")
        receive(receipts, requests, "P-101", "09:40")
        self.assertEqual(receipts, {"P-101": {"parcel": "P-101", "received_at": "09:15", "request_id": None}})
        self.assertEqual(links, {"P-101": "R-101"})
