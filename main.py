from __future__ import annotations
import sys
from beatgrid.startup import configure_startup_logging, show_startup_error

try:
    logger, log_path = configure_startup_logging()
except Exception as error:
    show_startup_error(
        f"오류 기록 기능을 초기화하지 못했습니다.\n\n{error}\n\n"
        "사용자 권한과 디스크 여유 공간을 확인한 뒤 다시 실행해 주세요."
    )
    sys.exit(1)

try:
    # Configure file logging before importing Qt or other application modules.
    from beatgrid.gui import main
    main()
except Exception as error:
    logger.exception("Application failed during startup or main event loop")
    show_startup_error(
        f"프로그램을 시작하거나 실행하는 중 오류가 발생했습니다.\n\n{error}\n\n오류 기록: {log_path}"
    )
    sys.exit(1)
