import React from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PropertyDetailModal } from "../components/properties/PropertyDetailModal";
import type { Property } from "../types";

const mockProperty: Property = {
  id: 101,
  property_code: "PR-101",
  title: "Utkal Heights Premium Residency",
  property_type: "Apartment",
  transaction_type: "Buy",
  configuration: "3BHK",
  location: "Patia",
  full_address: "Plot 45B, KIIT Square, Patia, Bhubaneswar, Odisha 751024",
  price: 7800000,
  price_note: "Negotiable",
  area_sqft: 1650,
  carpet_area_sqft: 1320,
  built_up_area_sqft: 1500,
  bedrooms: 3,
  bathrooms: 3,
  furnishing: "Semi-Furnished",
  facing: "East",
  parking: "1 Covered Car Parking",
  amenities: ["Power Backup", "Gymnasium", "Swimming Pool", "24x7 Security"],
  description: "Spacious 3BHK flat in prime Patia locality with modern amenities and wide balcony view.",
  builder_or_owner: "Utkal Builders Ltd",
  contact_details: "+91 98765 43210 (Demo Contact)",
  availability_status: "Available",
  listing_date: "2026-11-20",
  images: [
    "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1200&q=80",
    "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=800&q=80",
    "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=800&q=80",
  ],
  data_source: "Builder Supplied",
  verification_status: "Verified",
  is_demo: true,
  created_at: "2026-11-20T10:00:00Z",
  updated_at: "2026-11-20T10:00:00Z",
};

describe("PropertyDetailModal Component", () => {
  it("renders with upper-left close button, property title, ID, and listing status", () => {
    const handleClose = vi.fn();
    const handleToggle = vi.fn();

    render(
      <PropertyDetailModal
        property={mockProperty}
        onClose={handleClose}
        onToggleStatus={handleToggle}
      />
    );

    // Verify upper-left close button exists
    const closeBtn = screen.getByTestId("modal-close-upper-left");
    expect(closeBtn).toBeInTheDocument();

    // Verify Title & Code
    expect(screen.getByRole("heading", { name: "Utkal Heights Premium Residency" })).toBeInTheDocument();
    expect(screen.getAllByText("PR-101").length).toBeGreaterThanOrEqual(1);

    // Clicking upper-left close button calls onClose
    fireEvent.click(closeBtn);
    expect(handleClose).toHaveBeenCalledTimes(1);
  });

  it("navigates image gallery thumbnails and updates counter", async () => {
    const user = userEvent.setup();
    const handleClose = vi.fn();

    render(
      <PropertyDetailModal
        property={mockProperty}
        onClose={handleClose}
      />
    );

    // Photo counter initially 1 of 3
    expect(screen.getByText("Photo 1 of 3")).toBeInTheDocument();

    // Click next photo button
    const nextBtn = screen.getByTestId("gallery-next-btn");
    await user.click(nextBtn);
    expect(screen.getByText("Photo 2 of 3")).toBeInTheDocument();

    // Click previous photo button
    const prevBtn = screen.getByTestId("gallery-prev-btn");
    await user.click(prevBtn);
    expect(screen.getByText("Photo 1 of 3")).toBeInTheDocument();
  });

  it("renders all sections A through F with database values", () => {
    render(
      <PropertyDetailModal
        property={mockProperty}
        onClose={vi.fn()}
      />
    );

    // Section A: Basic Info
    expect(screen.getByText(/A\. Basic Information/i)).toBeInTheDocument();
    expect(screen.getByText("Semi-Furnished")).toBeInTheDocument();

    // Section B: Pricing
    expect(screen.getByText(/B\. Pricing & Commercials/i)).toBeInTheDocument();
    expect(screen.getByText(/₹78 Lakh/)).toBeInTheDocument();

    // Section C: Location
    expect(screen.getByText(/C\. Location & Connectivity/i)).toBeInTheDocument();
    expect(screen.getByText(/Plot 45B, KIIT Square/)).toBeInTheDocument();

    // Section D: Specifications
    expect(screen.getByText(/D\. Property Specifications/i)).toBeInTheDocument();
    expect(screen.getByText("1320 sq ft")).toBeInTheDocument();

    // Section E: Description & Amenities
    expect(screen.getByText(/E\. Complete Property Description & Amenities/i)).toBeInTheDocument();
    expect(screen.getByText("Swimming Pool")).toBeInTheDocument();

    // Section F: Listing Info & Data Provenance
    expect(screen.getByText(/F\. Listing Information & Data Provenance/i)).toBeInTheDocument();
    expect(screen.getByText("Utkal Builders Ltd")).toBeInTheDocument();
  });

  it("closes modal on Escape key press", () => {
    const handleClose = vi.fn();

    render(
      <PropertyDetailModal
        property={mockProperty}
        onClose={handleClose}
      />
    );

    fireEvent.keyDown(window, { key: "Escape" });
    expect(handleClose).toHaveBeenCalledTimes(1);
  });
});
