import os
import logging
from datetime import datetime

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

logger = logging.getLogger(__name__)


class ChartBuilder:
    def __init__(self, output_dir="data"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def build_comparison_chart(self, df, symbol_a, symbol_b):
        """
        df должен содержать колонки:
        date, A_norm, B_norm
        """
        if df is None or df.empty:
            raise ValueError("Пустые данные для построения графика")

        fig, ax = plt.subplots(figsize=(12, 6))

        start_a = df.iloc[0]["A_norm"]
        start_b = df.iloc[0]["B_norm"]

        for i in range(len(df) - 1):
            start = df.iloc[i]["date"]
            end = df.iloc[i + 1]["date"]

            a_val = df.iloc[i]["A_norm"] - start_a
            b_val = df.iloc[i]["B_norm"] - start_b

            if b_val > a_val:
                color = "#dbeafe"  # синий фон
            elif a_val > b_val:
                color = "#fee2e2"  # красный фон
            else:
                color = "#f3f4f6"  # нейтральный

            ax.axvspan(start, end, color=color, alpha=0.7)

        ax.plot(df["date"], df["A_norm"], linewidth=2, label=symbol_a)
        ax.plot(df["date"], df["B_norm"], linewidth=2, label=symbol_b)

        ax.set_title(f"{symbol_a} vs {symbol_b} - Performance за 30 дней", fontsize=14)
        ax.set_xlabel("Дата")
        ax.set_ylabel("Нормализованная доходность (база = 100)")
        ax.legend()
        ax.grid(True, alpha=0.3)

        plt.xticks(rotation=45)
        plt.tight_layout()

        filename = f"compare_{symbol_a}_{symbol_b}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.output_dir, filename)

        fig.savefig(filepath, dpi=150, bbox_inches="tight")
        plt.close(fig)

        logger.info(f"Comparison chart saved: {filepath}")
        return filepath

    def export_comparison_csv(self, df, symbol_a, symbol_b):
        """
        Экспорт данных сравнения в CSV.
        """
        if df is None or df.empty:
            raise ValueError("Пустые данные для экспорта CSV")

        export_df = df.copy()

        if "date" in export_df.columns:
            try:
                export_df["date"] = export_df["date"].astype(str)
            except Exception:
                pass

        filename = f"compare_{symbol_a}_{symbol_b}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(self.output_dir, filename)

        export_df.to_csv(filepath, index=False, encoding="utf-8-sig")

        logger.info(f"Comparison CSV saved: {filepath}")
        return filepath

    def build_summary(self, df, symbol_a, symbol_b):
        if df is None or df.empty:
            return "❌ Нет данных для сравнения."

        a_start = df.iloc[0]["A_norm"]
        a_end = df.iloc[-1]["A_norm"]
        b_start = df.iloc[0]["B_norm"]
        b_end = df.iloc[-1]["B_norm"]

        a_perf = ((a_end / a_start) - 1) * 100
        b_perf = ((b_end / b_start) - 1) * 100

        a_wins = int((df["A_norm"] > df["B_norm"]).sum())
        b_wins = int((df["B_norm"] > df["A_norm"]).sum())
        ties = int((df["A_norm"] == df["B_norm"]).sum())

        if a_end > b_end:
            leader = symbol_a
        elif b_end > a_end:
            leader = symbol_b
        else:
            leader = "Паритет"

        spread = abs(a_perf - b_perf)

        summary = (
            f"📊 Сравнение {symbol_a} vs {symbol_b} за 30 дней\n\n"
            f"{symbol_a}: {a_perf:+.2f}%\n"
            f"{symbol_b}: {b_perf:+.2f}%\n\n"
            f"Лидер на конец периода: {leader}\n"
            f"Дней преимущества {symbol_a}: {a_wins}\n"
            f"Дней преимущества {symbol_b}: {b_wins}\n"
        )

        if ties > 0:
            summary += f"Дней паритета: {ties}\n"

        summary += f"\nРазрыв на конец периода: {spread:.2f} п.п."

        return summary
