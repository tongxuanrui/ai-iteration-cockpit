"""The existing counter records parcels with a registered return request."""


def receive(receipts, requests, parcel, received_at):
    if parcel in receipts:
        return dict(receipts[parcel])
    request_id = next((key for key, value in requests.items() if value == parcel), None)
    if request_id is None:
        raise ValueError("request required")
    receipt = {"parcel": parcel, "received_at": received_at, "request_id": request_id}
    receipts[parcel] = receipt
    return dict(receipt)
