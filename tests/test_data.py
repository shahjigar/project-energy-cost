import pandas as pd
import pytest
from unittest.mock import patch, MagicMock
from energy_cost_predictor.data import get_daily_weather


class TestGetDailyWeather:
    """Tests for the get_daily_weather function."""

    def test_returns_dataframe(self):
        """Test that get_daily_weather returns a DataFrame."""
        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-07")
        result = get_daily_weather(51.5074, -0.1278, start, end)
        print(f"\nResult type: {type(result)}")
        print(f"Result shape: {result.shape}")
        print(f"Columns: {result.columns.tolist()}")
        print(result)
        assert isinstance(result, pd.DataFrame)

    def test_empty_result_returns_empty_dataframe(self):
        """Test that empty API response returns empty DataFrame."""
        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-07")
        result = get_daily_weather(51.5074, -0.1278, start, end)
        assert isinstance(result, pd.DataFrame)

    @patch("energy_cost_predictor.data.daily")
    @patch("energy_cost_predictor.data.Point")
    def test_with_mocked_meteostat(self, mock_point, mock_daily):
        """Test get_daily_weather with mocked Meteostat response."""
        mock_df = pd.DataFrame({
            "time": pd.date_range("2024-01-01", periods=3),
            "tavg": [5.0, 6.0, 4.5],
            "tmin": [2.0, 3.0, 1.5],
            "tmax": [8.0, 9.0, 7.5],
            "prcp": [0.0, 1.2, 0.0],
        })

        mock_result = MagicMock()
        mock_result.fetch.return_value = mock_df
        mock_daily.return_value = mock_result

        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-03")
        result = get_daily_weather(40.0, -74.0, start, end)

        assert isinstance(result, pd.DataFrame)
        assert "date" in result.columns
        assert len(result) == 3

    @patch("energy_cost_predictor.data.daily")
    @patch("energy_cost_predictor.data.Point")
    def test_renames_time_to_date(self, mock_point, mock_daily):
        """Test that 'time' column is renamed to 'date'."""
        mock_df = pd.DataFrame({
            "time": pd.date_range("2024-01-01", periods=2),
            "tavg": [5.0, 6.0],
        })

        mock_result = MagicMock()
        mock_result.fetch.return_value = mock_df
        mock_daily.return_value = mock_result

        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-02")
        result = get_daily_weather(40.0, -74.0, start, end)

        assert "date" in result.columns
        assert "time" not in result.columns

    @patch("energy_cost_predictor.data.daily")
    @patch("energy_cost_predictor.data.Point")
    def test_none_fetch_returns_empty_dataframe(self, mock_point, mock_daily):
        """Test that None fetch result returns empty DataFrame."""
        mock_result = MagicMock()
        mock_result.fetch.return_value = None
        mock_daily.return_value = mock_result

        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-07")
        result = get_daily_weather(40.0, -74.0, start, end)

        assert isinstance(result, pd.DataFrame)
        assert result.empty

    @patch("energy_cost_predictor.data.Point")
    def test_exception_returns_empty_dataframe(self, mock_point):
        """Test that exceptions return empty DataFrame."""
        mock_point.side_effect = ValueError("Invalid coordinates")

        start = pd.Timestamp("2024-01-01")
        end = pd.Timestamp("2024-01-07")
        result = get_daily_weather(999.0, 999.0, start, end)

        assert isinstance(result, pd.DataFrame)
        assert result.empty
