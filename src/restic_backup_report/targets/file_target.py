from restic_backup_report.errors.target_error import TargetError
from restic_backup_report.reports.base_report import Report
from restic_backup_report.utils.console import request_attribute

from .base_target import Target, InputType


class FileTarget(Target):


    def _inputs(self) -> None:
        super()._inputs()

        self.path = request_attribute(
            "path", 
            InputType.FILE
        )

    
    def _create(self, definition: dict) -> None:
        super()._create(definition)

        self.path = definition["config"]["path"]


    def validator_schema(self) -> dict:
        return {
            "path": {
                "type": "string",
                "required": True,
            }
        }


    def send(self, report: Report) -> None:
        try:
            with open(self.path, 'a') as f:
                f.write(report.render())
                
        except Exception as e:
            raise TargetError("Failed to send report to target",
                e.with_traceback())
        


    @staticmethod
    def encrypted_fields() -> dict[str, str]:
        return {}        


    def to_dict(self) -> dict:
        return {
            "path": self.path
        }