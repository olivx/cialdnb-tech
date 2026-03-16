class DomainError(Exception):  # pragma: no cover
    def __init__(self, field_details: dict[str, str]) -> None:
        self.field_details = field_details


class IntegrityError(DomainError): ...
