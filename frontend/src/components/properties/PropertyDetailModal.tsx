import React, { useEffect, useState } from "react";
import {
  Building2,
  Calendar,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Compass,
  Expand,
  FileText,
  IndianRupee,
  Layers,
  MapPin,
  Maximize2,
  Minimize2,
  Phone,
  ShieldCheck,
  Tag,
  User,
  X,
} from "lucide-react";
import { formatINR } from "../../utils/format";
import { Badge, Button } from "../ui/primitives";
import { getPropertyFallbackImage } from "../../utils/propertyImageFallback";
import type { Property } from "../../types";

interface PropertyDetailModalProps {
  property: Property | null;
  onClose: () => void;
  onToggleStatus?: (prop: Property, newStatus: string) => void;
}

export function PropertyDetailModal({
  property,
  onClose,
  onToggleStatus,
}: PropertyDetailModalProps) {
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [fullscreenLightbox, setFullscreenLightbox] = useState(false);

  // Close on Escape key & manage body scroll locking
  useEffect(() => {
    if (!property) return;
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (fullscreenLightbox) {
          setFullscreenLightbox(false);
        } else {
          onClose();
        }
      } else if (e.key === "ArrowLeft") {
        handlePrevImage();
      } else if (e.key === "ArrowRight") {
        handleNextImage();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = originalOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [property, fullscreenLightbox]);

  // Reset active image on property change
  useEffect(() => {
    setActiveImageIndex(0);
    setFullscreenLightbox(false);
  }, [property?.id]);

  if (!property) return null;

  const images = property.images && property.images.length > 0
    ? property.images
    : [getPropertyFallbackImage(property.property_type, property.configuration)];

  const handleNextImage = () => {
    setActiveImageIndex((prev) => (prev + 1) % images.length);
  };

  const handlePrevImage = () => {
    setActiveImageIndex((prev) => (prev - 1 + images.length) % images.length);
  };

  const pricePerSqFt = property.area_sqft > 0
    ? Math.round(property.price / property.area_sqft)
    : null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-2 sm:p-4 md:p-6 overflow-y-auto animate-fadeIn"
        role="dialog"
        aria-modal="true"
        aria-labelledby="property-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget) {
            onClose();
          }
        }}
      >
        {/* Main Modal Card */}
        <div
          className="relative w-full max-w-4xl max-h-[92vh] rounded-2xl border border-[#E5EAE6] bg-white shadow-2xl flex flex-col overflow-hidden"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Top Section with Upper-Left Close Button */}
          <div className="flex items-center justify-between border-b border-[#E5EAE6] bg-[#FAFBF9] px-4 sm:px-6 py-3.5 shrink-0">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                onClick={onClose}
                data-testid="modal-close-upper-left"
                aria-label="Close property details"
                className="rounded-xl border border-[#D5DCD7] bg-white p-2 text-[#495750] shadow-sm hover:bg-[#EAF2ED] hover:text-[#08634F] hover:border-[#13856A] transition-all cursor-pointer shrink-0 focus:outline-none focus:ring-2 focus:ring-[#13856A]"
                title="Close (Esc)"
              >
                <X className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-[#13856A] uppercase tracking-wider">
                    {property.property_code}
                  </span>
                  <span className="text-[#B8C5BD]">•</span>
                  <span className="text-xs text-[#68766F] truncate">
                    {property.location}, Bhubaneswar
                  </span>
                </div>
                <h2
                  id="property-modal-title"
                  className="text-base sm:text-lg font-bold text-[#192B25] truncate tracking-tight"
                >
                  {property.title}
                </h2>
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <Badge tone={property.availability_status === "Available" ? "success" : "danger"}>
                {property.availability_status}
              </Badge>
              <Badge tone="neutral" className="hidden sm:inline-flex">
                {property.transaction_type}
              </Badge>
            </div>
          </div>

          {/* Modal Scrollable Body */}
          <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
            {/* 1. Property Image Gallery */}
            <div className="space-y-2">
              <div className="relative h-64 sm:h-80 md:h-96 w-full rounded-2xl overflow-hidden bg-slate-900 border border-[#E5EAE6] group">
                <img
                  src={images[activeImageIndex]}
                  alt={`${property.title} - photo ${activeImageIndex + 1}`}
                  loading="lazy"
                  onError={(e) => {
                    e.currentTarget.src = getPropertyFallbackImage(
                      property.property_type,
                      property.configuration
                    );
                  }}
                  className="h-full w-full object-cover transition-transform duration-300"
                />

                {/* Top overlay pills */}
                <div className="absolute top-3 left-3 flex items-center gap-2 pointer-events-none">
                  <span className="rounded-lg bg-black/70 px-2.5 py-1 text-xs font-semibold text-white backdrop-blur-sm shadow">
                    Photo {activeImageIndex + 1} of {images.length}
                  </span>
                  <span className="rounded-lg bg-black/70 px-2.5 py-1 text-[11px] font-medium text-emerald-300 backdrop-blur-sm shadow">
                    {property.configuration} • {property.property_type}
                  </span>
                </div>

                {/* Fullscreen Button */}
                <button
                  type="button"
                  onClick={() => setFullscreenLightbox(true)}
                  className="absolute top-3 right-3 rounded-lg bg-black/60 p-2 text-white hover:bg-black/90 backdrop-blur-sm transition-colors cursor-pointer"
                  title="View Fullscreen"
                  aria-label="View Fullscreen"
                >
                  <Maximize2 className="h-4 w-4" />
                </button>

                {/* Navigation arrows if multiple images */}
                {images.length > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={handlePrevImage}
                      data-testid="gallery-prev-btn"
                      aria-label="Previous photo"
                      className="absolute left-3 top-1/2 -translate-y-1/2 rounded-full bg-black/60 p-2.5 text-white hover:bg-black/90 backdrop-blur-sm transition-all opacity-90 hover:opacity-100 hover:scale-110 shadow-lg cursor-pointer"
                    >
                      <ChevronLeft className="h-5 w-5" />
                    </button>
                    <button
                      type="button"
                      onClick={handleNextImage}
                      data-testid="gallery-next-btn"
                      aria-label="Next photo"
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full bg-black/60 p-2.5 text-white hover:bg-black/90 backdrop-blur-sm transition-all opacity-90 hover:opacity-100 hover:scale-110 shadow-lg cursor-pointer"
                    >
                      <ChevronRight className="h-5 w-5" />
                    </button>
                  </>
                )}

                {/* Bottom Disclaimer */}
                <div className="absolute bottom-2.5 left-3 right-3 flex items-center justify-between pointer-events-none">
                  <span className="rounded-md bg-black/65 px-2.5 py-1 text-[10px] text-white/90 backdrop-blur-sm">
                    Demo • Illustrative Architecture Photograph (Odisha Market Inventory)
                  </span>
                  {property.availability_status === "Available" && (
                    <span className="rounded-md bg-emerald-950/80 px-2.5 py-1 text-[10px] font-semibold text-emerald-300 backdrop-blur-sm border border-emerald-500/30">
                      ✓ Ready for Site Visit
                    </span>
                  )}
                </div>
              </div>

              {/* Thumbnail Strip */}
              {images.length > 1 && (
                <div className="flex items-center gap-2.5 overflow-x-auto pb-1 pt-0.5">
                  {images.map((img, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setActiveImageIndex(idx)}
                      aria-label={`View photo ${idx + 1}`}
                      className={`relative h-16 w-24 shrink-0 rounded-xl overflow-hidden border-2 transition-all cursor-pointer ${
                        activeImageIndex === idx
                          ? "border-[#13856A] shadow-md ring-2 ring-[#13856A]/25 scale-102"
                          : "border-[#E5EAE6] opacity-70 hover:opacity-100"
                      }`}
                    >
                      <img
                        src={img}
                        alt={`Thumbnail ${idx + 1}`}
                        className="h-full w-full object-cover"
                        onError={(e) => {
                          e.currentTarget.src = getPropertyFallbackImage(
                            property.property_type,
                            property.configuration
                          );
                        }}
                      />
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* 2. Structured Information Sections */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Section A: Basic Information */}
              <div className="rounded-2xl border border-[#E5EAE6] bg-[#FAFBF9] p-4 space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#13856A] flex items-center gap-1.5">
                  <Building2 className="h-4 w-4" /> A. Basic Information
                </h3>
                <div className="grid grid-cols-2 gap-2.5 text-xs">
                  <div>
                    <span className="text-[#68766F] block">Property Name</span>
                    <span className="font-semibold text-[#192B25]">{property.title}</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Property ID</span>
                    <span className="font-semibold text-[#192B25]">{property.property_code}</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Category / Type</span>
                    <span className="font-semibold text-[#192B25]">
                      {property.transaction_type} • {property.property_type}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Configuration</span>
                    <span className="font-semibold text-[#192B25]">{property.configuration}</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Furnishing Status</span>
                    <span className="font-semibold text-[#192B25]">{property.furnishing}</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Availability</span>
                    <span className="font-semibold text-[#192B25]">{property.availability_status}</span>
                  </div>
                </div>
              </div>

              {/* Section B: Pricing */}
              <div className="rounded-2xl border border-[#C6E6DC] bg-[#F4FAF8] p-4 space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#08634F] flex items-center gap-1.5">
                  <IndianRupee className="h-4 w-4" /> B. Pricing &amp; Commercials
                </h3>
                <div className="space-y-2 text-xs">
                  <div>
                    <span className="text-[#68766F] block">Asking Price</span>
                    <span className="text-2xl font-black text-[#08634F]">
                      {formatINR(property.price)}
                      {property.transaction_type === "Rent" && (
                        <span className="text-sm font-normal text-[#495750]"> / month</span>
                      )}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2.5 pt-1 border-t border-[#D5EFE7]">
                    <div>
                      <span className="text-[#68766F] block">Rate / Sq Ft</span>
                      <span className="font-bold text-[#192B25]">
                        {pricePerSqFt ? `₹${pricePerSqFt.toLocaleString("en-IN")} / sq ft` : "N/A"}
                      </span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">Price Note</span>
                      <span className="font-medium text-[#192B25]">{property.price_note || "All-inclusive Base"}</span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">Negotiability</span>
                      <span className="font-medium text-[#192B25]">Negotiable on Token (Demo)</span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">Stamp Duty &amp; Registration</span>
                      <span className="font-medium text-[#192B25]">Govt. Scale (~7% in Odisha)</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Section C: Location */}
              <div className="rounded-2xl border border-[#E5EAE6] bg-[#FAFBF9] p-4 space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#13856A] flex items-center gap-1.5">
                  <MapPin className="h-4 w-4" /> C. Location &amp; Connectivity
                </h3>
                <div className="space-y-2 text-xs">
                  <div>
                    <span className="text-[#68766F] block">Complete Address</span>
                    <span className="font-semibold text-[#192B25]">{property.full_address}</span>
                  </div>
                  <div className="grid grid-cols-2 gap-2.5">
                    <div>
                      <span className="text-[#68766F] block">Micro-Market / Locality</span>
                      <span className="font-semibold text-[#192B25]">{property.location}</span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">City &amp; State</span>
                      <span className="font-semibold text-[#192B25]">Bhubaneswar, Odisha</span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">Facing Direction</span>
                      <span className="font-medium text-[#192B25] flex items-center gap-1">
                        <Compass className="h-3.5 w-3.5 text-[#13856A]" /> {property.facing || "East"}
                      </span>
                    </div>
                    <div>
                      <span className="text-[#68766F] block">Project / Society</span>
                      <span className="font-medium text-[#192B25]">{property.project_name || "Independent / Standalone"}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Section D: Property Specifications */}
              <div className="rounded-2xl border border-[#E5EAE6] bg-[#FAFBF9] p-4 space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#13856A] flex items-center gap-1.5">
                  <Layers className="h-4 w-4" /> D. Property Specifications
                </h3>
                <div className="grid grid-cols-2 gap-2.5 text-xs">
                  <div>
                    <span className="text-[#68766F] block">Super Built-up Area</span>
                    <span className="font-bold text-[#192B25]">{property.area_sqft} sq ft</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Carpet Area (Usable)</span>
                    <span className="font-bold text-[#192B25]">
                      {property.carpet_area_sqft ? `${property.carpet_area_sqft} sq ft` : "Per RERA disclosure"}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Built-up Area</span>
                    <span className="font-medium text-[#192B25]">
                      {property.built_up_area_sqft ? `${property.built_up_area_sqft} sq ft` : "N/A"}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Bedrooms / Bathrooms</span>
                    <span className="font-semibold text-[#192B25]">
                      {property.bedrooms} Beds • {property.bathrooms} Baths
                    </span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Parking</span>
                    <span className="font-medium text-[#192B25]">{property.parking || "1 Covered"}</span>
                  </div>
                  <div>
                    <span className="text-[#68766F] block">Transaction Mode</span>
                    <span className="font-medium text-[#192B25]">Direct Allotment / Resale</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Section E: Complete Description & Amenities */}
            <div className="rounded-2xl border border-[#E5EAE6] bg-[#FAFBF9] p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#13856A] flex items-center gap-1.5">
                <FileText className="h-4 w-4" /> E. Complete Property Description &amp; Amenities
              </h3>
              <p className="text-xs text-[#2A3B35] leading-relaxed whitespace-pre-line">
                {property.description}
              </p>

              {property.amenities && property.amenities.length > 0 && (
                <div className="pt-2 border-t border-[#E5EAE6]">
                  <span className="text-xs font-semibold text-[#192B25] block mb-2">Amenities &amp; Facilities:</span>
                  <div className="flex flex-wrap gap-2">
                    {property.amenities.map((amenity, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1 rounded-lg bg-white border border-[#D5DCD7] px-2.5 py-1 text-xs text-[#192B25] shadow-xs"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5 text-[#13856A]" />
                        {amenity}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Section F: Listing Information & Provenance */}
            <div className="rounded-2xl border border-[#E5EAE6] bg-[#FAFBF9] p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#13856A] flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4" /> F. Listing Information &amp; Data Provenance
              </h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="text-[#68766F] block">Builder / Owner</span>
                  <span className="font-semibold text-[#192B25]">{property.builder_or_owner}</span>
                </div>
                <div>
                  <span className="text-[#68766F] block">Contact Desk</span>
                  <span className="font-medium text-[#192B25]">{property.contact_details}</span>
                </div>
                <div>
                  <span className="text-[#68766F] block">Listing Date</span>
                  <span className="font-medium text-[#192B25]">{property.listing_date || "Active"}</span>
                </div>
                <div>
                  <span className="text-[#68766F] block">Verification Status</span>
                  <span className="font-semibold text-[#08634F]">
                    {property.verification_status || "Pending Verification"}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Modal Footer Controls */}
          <div className="flex items-center justify-between border-t border-[#E5EAE6] bg-[#FAFBF9] px-6 py-3 shrink-0">
            <div className="flex items-center gap-2">
              {onToggleStatus && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-[#68766F]">Change Status:</span>
                  <select
                    value={property.availability_status}
                    onChange={(e) => onToggleStatus(property, e.target.value)}
                    className="rounded-lg border border-[#E5EAE6] bg-white px-2.5 py-1 text-xs font-semibold text-[#192B25]"
                  >
                    <option value="Available">Available</option>
                    <option value="Reserved">Reserved</option>
                    <option value="Sold">Sold</option>
                    <option value="Rented">Rented</option>
                    <option value="Unavailable">Unavailable</option>
                  </select>
                </div>
              )}
            </div>

            <Button variant="outline" onClick={onClose}>
              Close Details
            </Button>
          </div>
        </div>
      </div>

      {/* Fullscreen Lightbox Overlay */}
      {fullscreenLightbox && (
        <div
          className="fixed inset-0 z-60 flex items-center justify-center bg-black/95 p-4 animate-fadeIn"
          onClick={() => setFullscreenLightbox(false)}
        >
          <button
            type="button"
            onClick={() => setFullscreenLightbox(false)}
            aria-label="Exit fullscreen"
            className="absolute top-4 right-4 rounded-full bg-white/20 p-2 text-white hover:bg-white/40 transition-colors cursor-pointer"
          >
            <X className="h-6 w-6" />
          </button>

          <img
            src={images[activeImageIndex]}
            alt={`${property.title} fullscreen`}
            className="max-h-[90vh] max-w-[90vw] object-contain rounded-xl shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          />

          {images.length > 1 && (
            <>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  handlePrevImage();
                }}
                className="absolute left-6 top-1/2 -translate-y-1/2 rounded-full bg-white/20 p-3 text-white hover:bg-white/40 transition-colors cursor-pointer"
              >
                <ChevronLeft className="h-7 w-7" />
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  handleNextImage();
                }}
                className="absolute right-6 top-1/2 -translate-y-1/2 rounded-full bg-white/20 p-3 text-white hover:bg-white/40 transition-colors cursor-pointer"
              >
                <ChevronRight className="h-7 w-7" />
              </button>
            </>
          )}

          <div className="absolute bottom-6 left-1/2 -translate-x-1/2 rounded-full bg-black/60 px-4 py-1.5 text-xs text-white backdrop-blur-md">
            Photo {activeImageIndex + 1} of {images.length} • Press Esc to exit
          </div>
        </div>
      )}
    </>
  );
}
