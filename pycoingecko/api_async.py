import aiohttp
import orjson
from aiohttp import ClientTimeout
from aiohttp_retry import ExponentialRetry, RetryClient

from .utils import func_args_preprocessing


class AsyncCoinGeckoAPI:
    __API_URL_BASE = "https://api.coingecko.com/api/v3/"
    __PRO_API_URL_BASE = "https://pro-api.coingecko.com/api/v3/"

    def __init__(
        self,
        api_key: str = "",
        retries: int = 5,
        demo_api_key: str = "",
    ) -> None:
        self.retries: int = retries
        self.extra_params: dict | None = None
        self.api_base_url: str = self.__API_URL_BASE

        if api_key:
            self.api_base_url = self.__PRO_API_URL_BASE
            self.extra_params = {"x_cg_pro_api_key": api_key}
        elif demo_api_key:
            self.extra_params = {"x_cg_demo_api_key": demo_api_key}

        self.request_timeout = ClientTimeout(total=120)
        self.session: RetryClient | None = None

    async def __aenter__(self) -> "AsyncCoinGeckoAPI":
        if self.session is None:
            retry_options = ExponentialRetry(
                attempts=self.retries,
                start_timeout=0.5,
                statuses={502, 503, 504},
            )
            self.session = RetryClient(
                raise_for_status=False,
                timeout=self.request_timeout,
                retry_options=retry_options,
            )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self.session is not None:
            await self.session.close()
            self.session = None

    @classmethod
    async def create(
        cls,
        api_key: str = "",
        retries: int = 5,
        demo_api_key: str = "",
    ) -> "AsyncCoinGeckoAPI":
        instance = cls(api_key, retries, demo_api_key)
        retry_options = ExponentialRetry(
            attempts=retries,
            start_timeout=0.5,
            statuses={502, 503, 504},
        )
        instance.session = RetryClient(
            raise_for_status=False,
            timeout=instance.request_timeout,
            retry_options=retry_options,
        )
        return instance

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def __request(self, url: str, params: dict) -> dict:
        # if using pro or demo version of CoinGecko with api key, inject key in every call
        if self.extra_params is not None:
            params.update(self.extra_params)

        try:
            async with self.session.get(
                url,
                params=params,
                timeout=self.request_timeout,
            ) as response:
                response.raise_for_status()

                data = await response.read()

                try:
                    content = orjson.loads(data)
                    return content
                except orjson.JSONDecodeError:
                    raise ValueError(f"Invalid JSON: {data}")
        except aiohttp.ClientResponseError as e:
            raise ValueError(f"Response error: {e.status} {e.message}") from e
        except aiohttp.ClientError as e:
            raise ValueError(f"Client error: {str(e)}") from e

    @staticmethod
    def __build_params(required: dict, optional: dict, extra: dict) -> dict:
        params = {}
        params.update(required)
        params.update({k: v for k, v in optional.items() if v is not None})
        params.update({k: v for k, v in extra.items() if v is not None})
        return params

    async def ping(self, **kwargs: dict) -> dict:
        """Check API server status"""
        url = f"{self.api_base_url}ping"
        return await self.__request(url, params=kwargs)

    async def key(self, **kwargs: dict) -> dict:
        """Monitor your account's API usage, including rate limits, monthly total credits, remaining credits, and more"""
        url = f"{self.api_base_url}key"
        return await self.__request(url, params=kwargs)

    # region Simple
    @func_args_preprocessing
    async def get_price(
        self,
        ids: str,
        vs_currencies: str,
        include_market_cap: bool = None,
        include_24hr_vol: bool = None,
        include_24hr_change: bool = None,
        include_last_updated_at: bool = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get the current price of any cryptocurrencies in any other supported currencies that you need"""
        url = f"{self.api_base_url}simple/price"
        required = {
            "ids": ids.replace(" ", ""),
            "vs_currencies": vs_currencies.replace(" ", ""),
        }
        optional = {
            "include_market_cap": include_market_cap,
            "include_24hr_vol": include_24hr_vol,
            "include_24hr_change": include_24hr_change,
            "include_last_updated_at": include_last_updated_at,
            "precision": precision,
        }
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_token_price(
        self,
        id: str,
        contract_addresses: str,
        vs_currencies: str,
        include_market_cap: bool = None,
        include_24hr_vol: bool = None,
        include_24hr_change: bool = None,
        include_last_updated_at: bool = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get the current price of any tokens on this coin (ETH only at this stage as per api docs) in any other supported currencies that you need"""
        url = f"{self.api_base_url}simple/token_price/{id}"
        required = {
            "contract_addresses": contract_addresses.replace(" ", ""),
            "vs_currencies": vs_currencies.replace(" ", ""),
        }
        optional = {
            "include_market_cap": include_market_cap,
            "include_24hr_vol": include_24hr_vol,
            "include_24hr_change": include_24hr_change,
            "include_last_updated_at": include_last_updated_at,
            "precision": precision,
        }
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_supported_vs_currencies(self, **kwargs: dict) -> dict:
        """Get list of supported_vs_currencies"""
        url = f"{self.api_base_url}simple/supported_vs_currencies"
        return await self.__request(url, params=kwargs)

    # endregion

    # region Coins
    @func_args_preprocessing
    async def get_coins(
        self,
        include_platform: bool = None,
        status: bool = None,
        **kwargs: dict,
    ) -> dict:
        """List all coins with data (name, price, market, developer, community, etc)"""
        url = f"{self.api_base_url}coins"
        optional = {
            "include_platform": include_platform,
            "status": status,
        }
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_top_gainers_losers(
        self,
        vs_currency: str,
        duration: str = None,
        top_coins: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get top gainers and losers"""
        url = f"{self.api_base_url}coins/top_gainers_losers"
        required = {"vs_currency": vs_currency}
        optional = {
            "duration": duration,
            "top_coins": top_coins,
        }
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coins_list_new(self, **kwargs: dict) -> dict:
        """This endpoint allows you to query the latest 200 coins that recently listed on CoinGecko"""
        url = f"{self.api_base_url}coins/list/new"
        return await self.__request(url, params=kwargs)

    @func_args_preprocessing
    async def get_coins_list(self, **kwargs: dict) -> dict:
        """List all supported coins id, name and symbol (no pagination required)"""
        url = f"{self.api_base_url}coins/list"
        return await self.__request(url, params=kwargs)

    @func_args_preprocessing
    async def get_coins_markets(
        self,
        vs_currency: str,
        ids: str = None,
        category: str = None,
        order: str = None,
        per_page: int = None,
        page: int = None,
        sparkline: bool = None,
        price_change_percentage: str = None,
        locale: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """List all supported coins price, market cap, volume, and market related data"""
        url = f"{self.api_base_url}coins/markets"
        required = {"vs_currency": vs_currency}
        optional = {
            "ids": ids,
            "category": category,
            "order": order,
            "per_page": per_page,
            "page": page,
            "sparkline": sparkline,
            "price_change_percentage": price_change_percentage,
            "locale": locale,
            "precision": precision,
        }
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_by_id(
        self,
        id: str,
        localization: bool = None,
        tickers: bool = None,
        market_data: bool = None,
        community_data: bool = None,
        developer_data: bool = None,
        sparkline: bool = None,
        **kwargs: dict,
    ) -> dict:
        """Get current data (name, price, market, ... including exchange tickers) for a coin"""
        url = f"{self.api_base_url}coins/{id}"
        optional = {
            "localization": localization,
            "tickers": tickers,
            "market_data": market_data,
            "community_data": community_data,
            "developer_data": developer_data,
            "sparkline": sparkline,
        }
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_ticker_by_id(
        self,
        id: str,
        exchange_ids: str = None,
        include_exchange_logo: bool = None,
        page: int = None,
        order: str = None,
        depth: bool = None,
        **kwargs: dict,
    ) -> dict:
        """Get coin tickers (paginated to 100 items)"""
        url = f"{self.api_base_url}coins/{id}/tickers"
        optional = {
            "exchange_ids": exchange_ids,
            "include_exchange_logo": include_exchange_logo,
            "page": page,
            "order": order,
            "depth": depth,
        }
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_history_by_id(
        self,
        id: str,
        date: str,
        localization: bool = None,
        **kwargs: dict,
    ) -> dict:
        """Get historical data (name, price, market, stats) at a given date for a coin"""
        url = f"{self.api_base_url}coins/{id}/history"
        required = {"date": date}
        optional = {"localization": localization}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_market_chart_by_id(
        self,
        id: str,
        vs_currency: str,
        days: int,
        interval: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get historical market data include price, market cap, and 24h volume (granularity auto)"""
        url = f"{self.api_base_url}coins/{id}/market_chart"
        required = {"vs_currency": vs_currency, "days": days}
        optional = {"interval": interval, "precision": precision}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_market_chart_range_by_id(
        self,
        id: str,
        vs_currency: str,
        from_timestamp: int,
        to_timestamp: int,
        interval: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get historical market data include price, market cap, and 24h volume within a range of timestamp (granularity auto)"""
        url = f"{self.api_base_url}coins/{id}/market_chart/range"
        required = {
            "vs_currency": vs_currency,
            "from": from_timestamp,
            "to": to_timestamp,
        }
        optional = {"interval": interval, "precision": precision}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_ohlc_by_id(
        self,
        id: str,
        vs_currency: str,
        days: int,
        interval: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get coin's OHLC"""
        url = f"{self.api_base_url}coins/{id}/ohlc"
        required = {"vs_currency": vs_currency, "days": days}
        optional = {"interval": interval, "precision": precision}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_ohlc_by_id_range(
        self,
        id: str,
        vs_currency: str,
        from_timestamp: int,
        to_timestamp: int,
        interval: str,
        **kwargs: dict,
    ) -> dict:
        """Get coin's OHLC within a range of timestamp"""
        url = f"{self.api_base_url}coins/{id}/ohlc/range"
        required = {
            "vs_currency": vs_currency,
            "from": from_timestamp,
            "to": to_timestamp,
            "interval": interval,
        }
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_circulating_supply_chart(
        self,
        id: str,
        days: int,
        interval: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get coin's circulating supply chart"""
        url = f"{self.api_base_url}coins/{id}/circulating_supply_chart"
        required = {"days": days}
        optional = {"interval": interval}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_circulating_supply_chart_range(
        self,
        id: str,
        from_timestamp: int,
        to_timestamp: int,
        **kwargs: dict,
    ) -> dict:
        """Get coin's circulating supply chart within a range of timestamp"""
        url = f"{self.api_base_url}coins/{id}/circulating_supply_chart/range"
        required = {"from": from_timestamp, "to": to_timestamp}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_total_supply_chart(
        self,
        id: str,
        days: int,
        interval: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get coin's total supply chart"""
        url = f"{self.api_base_url}coins/{id}/total_supply_chart"
        required = {"days": days}
        optional = {"interval": interval}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_total_supply_chart_range(
        self,
        id: str,
        from_timestamp: int,
        to_timestamp: int,
        **kwargs: dict,
    ) -> dict:
        """Get coin's total supply chart within a range of timestamp"""
        url = f"{self.api_base_url}coins/{id}/total_supply_chart/range"
        required = {"from": from_timestamp, "to": to_timestamp}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Contract
    @func_args_preprocessing
    async def get_coin_info_from_contract_address_by_id(
        self,
        id: str,
        contract_address: str,
        **kwargs: dict,
    ) -> dict:
        """Get coin info from contract address"""
        url = f"{self.api_base_url}coins/{id}/contract/{contract_address}"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_coin_market_chart_from_contract_address_by_id(
        self,
        id: str,
        contract_address: str,
        vs_currency: str,
        days: str,
        interval: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get historical market data include price, market cap, and 24h volume (granularity auto) from a contract address"""
        url = f"{self.api_base_url}coins/{id}/contract/{contract_address}/market_chart"
        required = {"vs_currency": vs_currency, "days": days}
        optional = {"interval": interval, "precision": precision}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_coin_market_chart_range_from_contract_address_by_id(
        self,
        id: str,
        contract_address: str,
        vs_currency: str,
        from_timestamp: int,
        to_timestamp: int,
        interval: str = None,
        precision: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get historical market data include price, market cap, and 24h volume within a range of timestamp (granularity auto) from a contract address"""
        url = f"{self.api_base_url}coins/{id}/contract/{contract_address}/market_chart/range"
        required = {
            "vs_currency": vs_currency,
            "from": from_timestamp,
            "to": to_timestamp,
        }
        optional = {"interval": interval, "precision": precision}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Asset Platforms
    @func_args_preprocessing
    async def get_asset_platforms(self, filter: str = None, **kwargs: dict) -> dict:
        """List all asset platforms (Blockchain networks)"""
        url = f"{self.api_base_url}asset_platforms"
        optional = {"filter": filter}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_asset_platform_by_id(
        self,
        asset_platform_id: str,
        **kwargs: dict,
    ) -> dict:
        """List all asset platforms (Blockchain networks) by platform id"""
        url = f"{self.api_base_url}token_lists/{asset_platform_id}/all.json"
        return await self.__request(url, kwargs)

    # endregion

    # region Categories
    @func_args_preprocessing
    async def get_coins_categories_list(self, **kwargs: dict) -> dict:
        """List all categories"""
        url = f"{self.api_base_url}coins/categories/list"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_coins_categories(self, order: str = None, **kwargs: dict) -> dict:
        """List all categories with market data"""
        url = f"{self.api_base_url}coins/categories"
        optional = {"order": order}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Exchanges
    @func_args_preprocessing
    async def get_exchanges_list(
        self,
        per_page: int = None,
        page: int = None,
        **kwargs: dict,
    ) -> dict:
        """List all exchanges"""
        url = f"{self.api_base_url}exchanges"
        optional = {"per_page": per_page, "page": page}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_exchanges_id_name_list(
        self,
        status: str = None,
        **kwargs: dict,
    ) -> dict:
        """List all supported markets id and name (no pagination required)"""
        url = f"{self.api_base_url}exchanges/list"
        optional = {"status": status}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_exchanges_by_id(self, id: str, **kwargs: dict) -> dict:
        """Get exchange volume in BTC and tickers"""
        url = f"{self.api_base_url}exchanges/{id}"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_exchanges_tickers_by_id(
        self,
        id: str,
        coin_ids: str = None,
        include_exchange_logo: bool = None,
        page: int = None,
        depth: bool = None,
        order: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get exchange tickers (paginated, 100 tickers per page)"""
        url = f"{self.api_base_url}exchanges/{id}/tickers"
        optional = {
            "coin_ids": coin_ids,
            "include_exchange_logo": include_exchange_logo,
            "page": page,
            "depth": depth,
            "order": order,
        }
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_exchanges_volume_chart_by_id(
        self,
        id: str,
        days: str,
        **kwargs: dict,
    ) -> dict:
        """Get volume chart data for a given exchange"""
        url = f"{self.api_base_url}exchanges/{id}/volume_chart"
        required = {"days": days}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_exchanges_volume_chart_by_id_within_time_range(
        self,
        id: str,
        from_timestamp: int,
        to_timestamp: int,
        **kwargs: dict,
    ) -> dict:
        """Get volume chart data for a given exchange within a time range"""
        url = f"{self.api_base_url}exchanges/{id}/volume_chart/range"
        required = {"from": from_timestamp, "to": to_timestamp}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Derivatives
    @func_args_preprocessing
    async def get_derivatives(self, **kwargs: dict) -> dict:
        """List all derivative tickers"""
        url = f"{self.api_base_url}derivatives"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_derivatives_exchanges(
        self,
        order: str = None,
        per_page: int = None,
        page: int = None,
        **kwargs: dict,
    ) -> dict:
        """List all derivative tickers"""
        url = f"{self.api_base_url}derivatives/exchanges"
        optional = {"order": order, "per_page": per_page, "page": page}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_derivatives_exchanges_by_id(
        self,
        id: str,
        include_tickers: str = None,
        **kwargs: dict,
    ) -> dict:
        """List all derivative tickers"""
        url = f"{self.api_base_url}derivatives/exchanges/{id}"
        optional = {"include_tickers": include_tickers}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_derivatives_exchanges_list(self, **kwargs: dict) -> dict:
        """List all derivative tickers"""
        url = f"{self.api_base_url}derivatives/exchanges/list"
        return await self.__request(url, kwargs)

    # endregion

    # region NFTS (BETA)
    @func_args_preprocessing
    async def get_nfts_list(
        self,
        order: str = None,
        per_page: int = None,
        page: int = None,
        **kwargs: dict,
    ) -> dict:
        """List all supported NFT ids, paginated by 100 items per page, paginated to 100 items"""
        url = f"{self.api_base_url}nfts/list"
        optional = {"order": order, "per_page": per_page, "page": page}
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_nfts_by_id(self, id: str, **kwargs: dict) -> dict:
        """Get current data (name, price_floor, volume_24h ...) for an NFT collection. native_currency (string) is only a representative of the currency"""
        url = f"{self.api_base_url}nfts/{id}"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_nfts_by_asset_platform_id_and_contract_address(
        self,
        asset_platform_id: str,
        contract_address: str,
        **kwargs: dict,
    ) -> dict:
        """Get current data (name, price_floor, volume_24h ...) for an NFT collection. native_currency (string) is only a representative of the currency"""
        url = f"{self.api_base_url}nfts/{asset_platform_id}/contract/{contract_address}"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_nfts_markets(
        self,
        asset_platform_id: str = None,
        order: str = None,
        per_page: int = None,
        page: int = None,
        **kwargs: dict,
    ) -> dict:
        """This endpoint allows you to query all the supported NFT collections with floor price, market cap, volume and market related data on CoinGecko"""
        url = f"{self.api_base_url}nfts/markets"
        optional = {
            "asset_platform_id": asset_platform_id,
            "order": order,
            "per_page": per_page,
            "page": page,
        }
        params = self.__build_params({}, optional, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_nfts_market_chart_by_id(
        self,
        id: str,
        days: str,
        **kwargs: dict,
    ) -> dict:
        """This endpoint allows you query historical market data of a NFT collection, including floor price, market cap, and 24h volume, by number of days away from now"""
        url = f"{self.api_base_url}nfts/{id}/market_chart"
        required = {"days": days}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_ntfs_market_chart_by_asset_platform_id_and_contract_address(
        self,
        asset_platform_id: str,
        contract_address: str,
        days: str,
        **kwargs,
    ) -> dict:
        """This endpoint allows you query historical market data of a NFT collection, including floor price, market cap, and 24h volume, by number of days away from now based on the provided contract address"""
        url = f"{self.api_base_url}nfts/{asset_platform_id}/contract/{contract_address}/market_chart"
        required = {"days": days}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    @func_args_preprocessing
    async def get_nfts_tickers_by_id(self, id: str, **kwargs: dict) -> dict:
        """This endpoint allows you to query the latest floor price and 24h volume of a NFT collection, on each NFT marketplace, e.g. OpenSea and LooksRare"""
        url = f"{self.api_base_url}nfts/{id}/tickers"
        return await self.__request(url, kwargs)

    # endregion

    # region Exchange Rates
    @func_args_preprocessing
    async def get_exchange_rates(self, **kwargs: dict) -> dict:
        """Get BTC-to-Currency exchange rates"""
        url = f"{self.api_base_url}exchange_rates"
        return await self.__request(url, kwargs)

    # endregion

    # region Search
    @func_args_preprocessing
    async def search(self, query: str, **kwargs: dict) -> dict:
        """Search for coins, categories and markets on CoinGecko"""
        url = f"{self.api_base_url}search"
        required = {"query": query}
        params = self.__build_params(required, {}, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Trending
    @func_args_preprocessing
    async def get_search_trending(self, **kwargs: dict) -> dict:
        """Get top 7 trending coin searches"""
        url = f"{self.api_base_url}search/trending"
        return await self.__request(url, kwargs)

    # endregion

    # region Global
    @func_args_preprocessing
    async def get_global(self, **kwargs: dict) -> dict:
        """Get cryptocurrency global data"""
        url = f"{self.api_base_url}global"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_global_decentralized_finance_defi(self, **kwargs: dict) -> dict:
        """Get cryptocurrency global decentralized finance(defi) data"""
        url = f"{self.api_base_url}global/decentralized_finance_defi"
        return await self.__request(url, kwargs)

    @func_args_preprocessing
    async def get_global_market_cap_chart(
        self,
        days: str,
        vs_currency: str = None,
        **kwargs: dict,
    ) -> dict:
        """Get cryptocurrency global market cap chart data"""
        url = f"{self.api_base_url}global/market_cap_chart"
        required = {"days": days}
        optional = {"vs_currency": vs_currency}
        params = self.__build_params(required, optional, kwargs)
        return await self.__request(url, params=params)

    # endregion

    # region Companies
    @func_args_preprocessing
    async def get_companies_public_treasury_by_coin_id(
        self,
        coin_id: str,
        **kwargs: dict,
    ) -> dict:
        """Get public companies data"""
        api_url = f"{self.api_base_url}companies/public_treasury/{coin_id}"
        return await self.__request(api_url, kwargs)

    # endregion
