terraform {
  required_version = ">= 1.7.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    azapi   = { source = "Azure/azapi", version = "~> 2.4" }
  }
}

provider "azurerm" {
  features {}
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}

provider "azapi" {
  skip_provider_registration = true
}

variable "location" {
  type    = string
  default = "uksouth"
}
variable "group_name" {
  type    = string
  default = "rg-purl-study"
}
variable "test_clock" {
  type    = bool
  default = false
}
