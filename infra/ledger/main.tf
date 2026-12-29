variable "region" { type = string }
variable "group" { type = string }
variable "suffix" { type = string }
terraform {
  required_providers {
    azapi = { source = "Azure/azapi" }
  }
}
resource "azurerm_storage_account" "store" {
  name                            = "purl${var.suffix}"
  resource_group_name             = var.group
  location                        = var.region
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
}
resource "azurerm_storage_container" "sealed" {
  for_each              = toset(["deploymentpackage", "warehouse"])
  name                  = each.value
  storage_account_id    = azurerm_storage_account.store.id
  container_access_type = "private"
}
resource "azapi_resource" "patterns" {
  type      = "Microsoft.Storage/storageAccounts/tableServices/tables@2023-05-01"
  parent_id = "${azurerm_storage_account.store.id}/tableServices/default"
  name      = "Patterns"
  body      = { properties = {} }
}
resource "azurerm_user_assigned_identity" "worker" {
  name                = "stitch-purl-${var.suffix}"
  resource_group_name = var.group
  location            = var.region
}
resource "azurerm_role_assignment" "access" {
  for_each = toset([
    "Storage Blob Data Owner", "Storage Table Data Contributor",
    "Storage Queue Data Contributor"
  ])
  scope                            = azurerm_storage_account.store.id
  role_definition_name             = each.value
  principal_id                     = azurerm_user_assigned_identity.worker.principal_id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}
output "account" { value = azurerm_storage_account.store.name }
output "client" { value = azurerm_user_assigned_identity.worker.client_id }
output "identity" { value = azurerm_user_assigned_identity.worker.id }
