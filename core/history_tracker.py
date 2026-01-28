"""History tracking for skill evaluations."""
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class HistoryTracker:
    """Track evaluation history over time."""

    def __init__(self, history_dir: str = ".skill_eval_history"):
        self.history_dir = Path(history_dir)
        self.history_dir.mkdir(exist_ok=True)
        self.history_file = self.history_dir / "history.jsonl"
        self.index_file = self.history_dir / "index.json"

    def save_evaluation(self, skill_path: str, result: Dict):
        """Save evaluation result to history."""
        skill_name = result.get("skill_name", "unknown")
        skill_history_dir = self.history_dir / skill_name
        skill_history_dir.mkdir(exist_ok=True)

        timestamp = result.get("timestamp", int(time.time()))
        timestamp_str = datetime.fromtimestamp(timestamp).strftime("%Y%m%d_%H%M%S")

        eval_file = skill_history_dir / f"eval_{timestamp_str}.json"
        eval_file.write_text(json.dumps(result, indent=2))

        # Append to history log
        with open(self.history_file, 'a') as f:
            log_entry = {
                "skill_path": skill_path,
                "skill_name": skill_name,
                "timestamp": timestamp,
                "score": result.get("total_score", 0),
                "grade": result.get("grade", "N/A"),
                "file": str(eval_file.relative_to(self.history_dir))
            }
            f.write(json.dumps(log_entry) + "\n")

        self._update_index(skill_name, timestamp, result)

    def get_history(self, skill_name: str) -> List[Dict]:
        """Get evaluation history for a skill."""
        skill_history_dir = self.history_dir / skill_name

        if not skill_history_dir.exists():
            return []

        history = []
        for eval_file in sorted(skill_history_dir.glob("eval_*.json")):
            try:
                with open(eval_file, 'r') as f:
                    result = json.load(f)
                    result["eval_file"] = str(eval_file)
                    history.append(result)
            except Exception as e:
                print(f"Error reading {eval_file}: {e}")

        return history

    def get_trend(self, skill_name: str) -> Dict:
        """Get score trend over time."""
        history = self.get_history(skill_name)

        if len(history) < 2:
            return {
                "trend": "insufficient_data",
                "scores": [],
                "improvement": 0
            }

        scores = [h.get("total_score", 0) for h in history]
        first_score = scores[0]
        first_score = scores[0]
        last_score = scores[-1]
        improvement = last_score - first_score
        
        if improvement > 5:
            trend = "improving"
        elif improvement < -5:
            trend = "declining"
        else:
            trend = "stable"
        
        change_percent = (improvement / first_score * 100) if first_score != 0 else 0
        
        return {
            "trend": trend,
            "scores": scores,
            "first_score": first_score,
            "last_score": last_score,
            "improvement": improvement,
            "change_percent": change_percent
        }

    def compare_evaluations(self, eval1_file: str, eval2_file: str) -> Dict:
        """Compare two evaluation results."""
        with open(eval1_file, 'r') as f:
            eval1 = json.load(f)
        with open(eval2_file, 'r') as f:
            eval2 = json.load(f)

        comparison = {
            "eval1": {
                "file": eval1_file,
                "score": eval1.get("total_score", 0),
                "timestamp": eval1.get("timestamp", 0),
                "grade": eval1.get("grade", "N/A")
            },
            "eval2": {
                "file": eval2_file,
                "score": eval2.get("total_score", 0),
                "timestamp": eval2.get("timestamp", 0),
                "grade": eval2.get("grade", "N/A")
            },
            "difference": eval2.get("total_score", 0) - eval1.get("total_score", 0),
            "dimension_changes": {}
        }

        # Compare each dimension
        for dim, data1 in eval1.get("dimension_scores", {}).items():
            data2 = eval2.get("dimension_scores", {}).get(dim, {})
            comparison["dimension_changes"][dim] = {
                "old": data1.get("score", 0),
                "new": data2.get("score", 0),
                "change": data2.get("score", 0) - data1.get("score", 0)
            }

        return comparison

    def _update_index(self, skill_name: str, timestamp: int, result: Dict):
        """Update the global index."""
        index = {}

        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    index = json.load(f)
            except Exception:
                pass

        if skill_name not in index:
            index[skill_name] = {
                "name": skill_name,
                "path": result.get("skill_path", ""),
                "evaluations": []
            }

        index[skill_name]["evaluations"].append(timestamp)
        index[skill_name]["last_evaluation"] = timestamp
        index[skill_name]["last_score"] = result.get("total_score", 0)
        index[skill_name]["last_grade"] = result.get("grade", "N/A")

        with open(self.index_file, 'w') as f:
            json.dump(index, f, indent=2)

    def list_all_skills(self) -> List[Dict]:
        """List all evaluated skills."""
        if not self.index_file.exists():
            return []

        with open(self.index_file, 'r') as f:
            index = json.load(f)

        return [
            {
                "name": skill_name,
                **data
            }
            for skill_name, data in index.items()
        ]

    def cleanup_old_evaluations(self, days: int = 30):
        """Remove evaluations older than specified days."""
        cutoff_time = time.time() - (days * 24 * 60 * 60)

        for skill_dir in self.history_dir.iterdir():
            if not skill_dir.is_dir():
                continue

            for eval_file in list(skill_dir.glob("eval_*.json")):
                if eval_file.stat().st_mtime < cutoff_time:
                    print(f"Removing old evaluation: {eval_file}")
                    eval_file.unlink()
