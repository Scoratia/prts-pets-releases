import os

from pathlib import Path

import sys

if sys.platform == 'darwin' and not os.environ.get('SSL_CERT_FILE'):

    bundle = Path(sys._MEIPASS) / 'cacert.pem'

    if bundle.is_file():

        os.environ['SSL_CERT_FILE'] = str(bundle)

from prts_pets.app.main import main

raise SystemExit(main())
