from strands import tool
from datetime import datetime, timedelta, timezone
import boto3
from boto3.dynamodb.conditions import Attr, Key
import os
import json
import decimal
import re
import uuid
from urllib.parse import urlparse, unquote
from typing import Dict, Any


class ToolsBase:
    
    @tool(name='date_now_information',description="Retrieve date now")
    def extract_date_now():
        now_utc = datetime.now(timezone.utc)

        # Convertir a UTC-6 (hora local)
        utc_minus_6 = timezone(timedelta(hours=-6))
        now_utc_6 = now_utc.astimezone(utc_minus_6)

        iso_format = now_utc_6.isoformat()

        response = {
            "TEXT": {
                "body": f"La fecha actual es {iso_format}"
            }
        }

        return response

