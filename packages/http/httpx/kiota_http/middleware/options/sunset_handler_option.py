from kiota_abstractions.request_option import RequestOption


class SunsetHandlerOption(RequestOption):
    """Config options for the SunsetHandler
    """

    SUNSET_HANDLER_OPTION_KEY = "SunsetHandlerOption"

    def __init__(self, enabled: bool = True) -> None:
        """Creates an instance of the sunset handler option.

        Args:
            enabled (bool, optional): Whether Sunset response headers are reported.
            Defaults to True.
        """
        self._enabled = enabled

    @property
    def enabled(self) -> bool:
        """Whether Sunset response headers are reported"""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    @staticmethod
    def get_key() -> str:
        return SunsetHandlerOption.SUNSET_HANDLER_OPTION_KEY
