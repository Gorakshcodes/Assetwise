"""
SAP BTP Client utility for authentication and API connections
Handles OAuth2 authentication and SAP API communication
"""

import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import requests
from requests_oauthlib import OAuth2Session
from oauthlib.oauth2 import BackendApplicationClient
import jwt
from cryptography.fernet import Fernet
import streamlit as st

logger = logging.getLogger(__name__)

class SAPBTPClient:
    """SAP Business Technology Platform API Client"""
    
    def __init__(self, instance_url: str = None, client_id: str = None, client_secret: str = None):
        self.instance_url = instance_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = None
        self.token_expires_at = None
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'APM-AI-Platform/1.0'
        })
        
    def authenticate(self) -> bool:
        """Authenticate with SAP BTP using OAuth2 Client Credentials flow"""
        try:
            if not all([self.instance_url, self.client_id, self.client_secret]):
                logger.error("Missing required SAP BTP connection parameters")
                return False
            
            # OAuth2 Client Credentials flow
            client = BackendApplicationClient(client_id=self.client_id)
            oauth = OAuth2Session(client=client)
            
            token_url = f"{self.instance_url}/oauth/token"
            
            # Request access token
            token_response = oauth.fetch_token(
                token_url=token_url,
                client_id=self.client_id,
                client_secret=self.client_secret,
                scope=['sap:equipment:read', 'sap:maintenance:read', 'sap:maintenance:write']
            )
            
            self.access_token = token_response['access_token']
            expires_in = token_response.get('expires_in', 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            # Update session with authorization header
            self.session.headers.update({
                'Authorization': f'Bearer {self.access_token}'
            })
            
            logger.info("Successfully authenticated with SAP BTP")
            return True
            
        except Exception as e:
            logger.error(f"SAP BTP authentication failed: {str(e)}")
            return False
    
    def _ensure_authenticated(self) -> bool:
        """Ensure valid authentication token exists"""
        if not self.access_token or datetime.now() >= self.token_expires_at:
            return self.authenticate()
        return True
    
    def test_connection(self) -> Dict[str, Any]:
        """Test connection to SAP BTP"""
        try:
            if not self._ensure_authenticated():
                return {"success": False, "error": "Authentication failed"}
            
            # Test API endpoint
            response = self.session.get(f"{self.instance_url}/api/v1/health")
            
            if response.status_code == 200:
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "response_time": response.elapsed.total_seconds(),
                    "server_time": datetime.now().isoformat(),
                    "api_version": response.headers.get('API-Version', 'Unknown')
                }
            else:
                return {
                    "success": False,
                    "error": f"API test failed with status {response.status_code}",
                    "details": response.text[:200]
                }
                
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Connection refused - check instance URL and network connectivity"}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Request timeout - SAP BTP may be unavailable"}
        except Exception as e:
            return {"success": False, "error": f"Unexpected error: {str(e)}"}
    
    def get_equipment_master_data(self, equipment_filter: str = None) -> List[Dict]:
        """Retrieve equipment master data from SAP"""
        try:
            if not self._ensure_authenticated():
                return []
            
            endpoint = f"{self.instance_url}/api/v1/equipment"
            params = {}
            
            if equipment_filter:
                params['filter'] = equipment_filter
            
            response = self.session.get(endpoint, params=params)
            response.raise_for_status()
            
            return response.json().get('equipment', [])
            
        except Exception as e:
            logger.error(f"Failed to retrieve equipment data: {str(e)}")
            return []
    
    def get_maintenance_orders(self, date_from: str = None, date_to: str = None) -> List[Dict]:
        """Retrieve maintenance orders from SAP"""
        try:
            if not self._ensure_authenticated():
                return []
            
            endpoint = f"{self.instance_url}/api/v1/maintenance/orders"
            params = {}
            
            if date_from:
                params['date_from'] = date_from
            if date_to:
                params['date_to'] = date_to
            
            response = self.session.get(endpoint, params=params)
            response.raise_for_status()
            
            return response.json().get('maintenance_orders', [])
            
        except Exception as e:
            logger.error(f"Failed to retrieve maintenance orders: {str(e)}")
            return []
    
    def create_maintenance_order(self, order_data: Dict) -> Optional[str]:
        """Create a new maintenance order in SAP"""
        try:
            if not self._ensure_authenticated():
                return None
            
            endpoint = f"{self.instance_url}/api/v1/maintenance/orders"
            
            response = self.session.post(endpoint, json=order_data)
            response.raise_for_status()
            
            result = response.json()
            return result.get('order_number')
            
        except Exception as e:
            logger.error(f"Failed to create maintenance order: {str(e)}")
            return None
    
    def update_equipment_status(self, equipment_id: str, status_data: Dict) -> bool:
        """Update equipment status in SAP"""
        try:
            if not self._ensure_authenticated():
                return False
            
            endpoint = f"{self.instance_url}/api/v1/equipment/{equipment_id}/status"
            
            response = self.session.put(endpoint, json=status_data)
            response.raise_for_status()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update equipment status: {str(e)}")
            return False
    
    def get_cost_centers(self) -> List[Dict]:
        """Retrieve cost centers from SAP"""
        try:
            if not self._ensure_authenticated():
                return []
            
            endpoint = f"{self.instance_url}/api/v1/finance/cost-centers"
            
            response = self.session.get(endpoint)
            response.raise_for_status()
            
            return response.json().get('cost_centers', [])
            
        except Exception as e:
            logger.error(f"Failed to retrieve cost centers: {str(e)}")
            return []
    
    def sync_pm_strategy(self, strategy_data: Dict) -> bool:
        """Synchronize PM strategy with SAP"""
        try:
            if not self._ensure_authenticated():
                return False
            
            endpoint = f"{self.instance_url}/api/v1/maintenance/strategies"
            
            response = self.session.post(endpoint, json=strategy_data)
            response.raise_for_status()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to sync PM strategy: {str(e)}")
            return False


class SAPConnectionManager:
    """Manages SAP BTP connections and credentials securely"""
    
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self._encryption_key = self._get_or_create_encryption_key()
        self._cipher = Fernet(self._encryption_key)
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for storing SAP credentials"""
        # In production, this should be stored securely (e.g., environment variable, key vault)
        key_env = os.getenv('SAP_ENCRYPTION_KEY')
        if key_env:
            return key_env.encode()
        
        # Generate new key (for demo purposes)
        return Fernet.generate_key()
    
    def save_connection(self, name: str, instance_url: str, client_id: str, 
                       client_secret: str, settings: Dict) -> bool:
        """Save SAP connection configuration securely"""
        try:
            # Encrypt sensitive data
            encrypted_client_secret = self._cipher.encrypt(client_secret.encode()).decode()
            
            connection_data = {
                'name': name,
                'instance_url': instance_url,
                'client_id': client_id,
                'client_secret_encrypted': encrypted_client_secret,
                'settings': json.dumps(settings),
                'created_at': datetime.now().isoformat(),
                'is_active': True
            }
            
            # Store in database
            query = """
            INSERT INTO sap_connections (name, instance_url, client_id, client_secret_encrypted, 
                                       settings, created_at, is_active)
            VALUES (%(name)s, %(instance_url)s, %(client_id)s, %(client_secret_encrypted)s,
                   %(settings)s, %(created_at)s, %(is_active)s)
            ON CONFLICT (name) DO UPDATE SET
                instance_url = EXCLUDED.instance_url,
                client_id = EXCLUDED.client_id,
                client_secret_encrypted = EXCLUDED.client_secret_encrypted,
                settings = EXCLUDED.settings,
                updated_at = NOW()
            """
            
            self.db_manager.execute_query(query, connection_data)
            return True
            
        except Exception as e:
            logger.error(f"Failed to save SAP connection: {str(e)}")
            return False
    
    def get_connection(self, name: str) -> Optional[Dict]:
        """Retrieve and decrypt SAP connection configuration"""
        try:
            query = "SELECT * FROM sap_connections WHERE name = %s AND is_active = TRUE"
            result = self.db_manager.fetch_one(query, (name,))
            
            if not result:
                return None
            
            # Decrypt client secret
            client_secret = self._cipher.decrypt(
                result['client_secret_encrypted'].encode()
            ).decode()
            
            return {
                'name': result['name'],
                'instance_url': result['instance_url'],
                'client_id': result['client_id'],
                'client_secret': client_secret,
                'settings': json.loads(result['settings']) if result['settings'] else {}
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve SAP connection: {str(e)}")
            return None
    
    def list_connections(self) -> List[Dict]:
        """List all active SAP connections (without sensitive data)"""
        try:
            query = """
            SELECT name, instance_url, created_at, updated_at, 
                   settings FROM sap_connections 
            WHERE is_active = TRUE ORDER BY created_at DESC
            """
            
            return self.db_manager.fetch_data(query)
            
        except Exception as e:
            logger.error(f"Failed to list SAP connections: {str(e)}")
            return []
    
    def delete_connection(self, name: str) -> bool:
        """Soft delete SAP connection"""
        try:
            query = "UPDATE sap_connections SET is_active = FALSE WHERE name = %s"
            self.db_manager.execute_query(query, (name,))
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete SAP connection: {str(e)}")
            return False
    
    def get_client(self, connection_name: str) -> Optional[SAPBTPClient]:
        """Get authenticated SAP BTP client"""
        connection = self.get_connection(connection_name)
        if not connection:
            return None
        
        client = SAPBTPClient(
            instance_url=connection['instance_url'],
            client_id=connection['client_id'],
            client_secret=connection['client_secret']
        )
        
        if client.authenticate():
            return client
        
        return None