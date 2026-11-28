import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, CheckCircle2, Image as ImageIcon, MapPin, Plus, Search, Sparkles, Trash2, Upload } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatINR } from "../utils/format";
import { Badge, Button, Card, ConfirmDialog, EmptyState, Modal, Skeleton } from "../components/ui/primitives";
import { PropertyDetailModal } from "../components/properties/PropertyDetailModal";
import { getPropertyFallbackImage } from "../utils/propertyImageFallback";
import type { Property, PropertyMatchResponse } from "../types";

const LOCALITIES = [
  "Patia",
  "Khandagiri",
  "Chandrasekharpur",
  "Nayapalli",
  "Saheed Nagar",
  "Tamando",
  "Hanspal",
  "Sundarpada",
  "Raghunathpur",
];

const PROPERTY_TYPES = ["Apartment", "Independent House", "Villa", "Plot", "Commercial", "Rental"];
const CONFIGS = ["1BHK", "2BHK", "3BHK", "4BHK", "Plot", "Commercial"];
const AVAILABILITY = ["Available", "Reserved", "Sold", "Rented", "Unavailable"];

export function PropertiesPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [locationFilter, setLocationFilter] = useState("All");
  const [configFilter, setConfigFilter] = useState("All");
  const [typeFilter, setTypeFilter] = useState("All");
  const [availFilter, setAvailFilter] = useState("All");

  // Matcher state
  const [matchOpen, setMatchOpen] = useState(false);
  const [matchLoc, setMatchLoc] = useState("Patia");
  const [matchCfg, setMatchCfg] = useState("2BHK");
  const [matchBudget, setMatchBudget] = useState("6500000");
  const [matchResult, setMatchResult] = useState<PropertyMatchResponse | null>(null);

  // Compare state
  const [compareIds, setCompareIds] = useState<number[]>([]);
  const [compareResult, setCompareResult] = useState<any | null>(null);
  const [compareOpen, setCompareOpen] = useState(false);

  // Add/Edit/Detail/Delete state
  const [formOpen, setFormOpen] = useState(false);
  const [detailProp, setDetailProp] = useState<Property | null>(null);
  const [galleryIndex, setGalleryIndex] = useState(0);
  const [deleteTarget, setDeleteTarget] = useState<Property | null>(null);
  const [customImages, setCustomImages] = useState<string[]>([]);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [formState, setFormState] = useState({
    title: "",
    property_type: "Apartment",
    transaction_type: "Buy",
    configuration: "2BHK",
    location: "Patia",
    full_address: "",
    price: "6200000",
    area_sqft: "1150",
    bedrooms: "2",
    bathrooms: "2",
    furnishing: "Semi-Furnished",
    description: "",
    builder_or_owner: "Demo Partner Builder",
    contact_details: "Demo Desk: +91-90000-00001",
    availability_status: "Available",
  });

  const { data: properties = [], isLoading } = useQuery({
    queryKey: ["properties", search, locationFilter, configFilter, typeFilter, availFilter],
    queryFn: () => {
      const p: Record<string, string> = {};
      if (search) p.search = search;
      if (locationFilter !== "All") p.location = locationFilter;
      if (configFilter !== "All") p.configuration = configFilter;
      if (typeFilter !== "All") p.property_type = typeFilter;
      if (availFilter !== "All") p.availability = availFilter;
      return api.listProperties(p);
    },
  });

  const handleRunMatcher = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.matchProperties({
        preferred_locality: matchLoc,
        configuration: matchCfg,
        max_budget: Number(matchBudget) || undefined,
      });
      setMatchResult(res);
    } catch (err: any) {
      notify("Matching Error", "error", err?.message);
    }
  };

  const handleCreateProperty = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createProperty({
        ...formState,
        price: Number(formState.price),
        area_sqft: Number(formState.area_sqft),
        bedrooms: Number(formState.bedrooms),
        bathrooms: Number(formState.bathrooms),
        amenities: ["Lift", "24x7 Security", "Power Backup"],
        images: customImages.length > 0 ? customImages : undefined,
      });
      notify("Property Added", "success", `${formState.title} saved to inventory.`);
      setFormOpen(false);
      setCustomImages([]);
      queryClient.invalidateQueries({ queryKey: ["properties"] });
    } catch (err: any) {
      notify("Save Failed", "error", err?.message);
    }
  };

  const handleToggleStatus = async (prop: Property, newStatus: string) => {
    try {
      await api.updateProperty(prop.id, { availability_status: newStatus });
      notify("Inventory Updated", "success", `${prop.title} marked ${newStatus}.`);
      queryClient.invalidateQueries({ queryKey: ["properties"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteProperty(deleteTarget.id);
      notify("Property Deleted", "info", `${deleteTarget.title} removed.`);
      setDeleteTarget(null);
      queryClient.invalidateQueries({ queryKey: ["properties"] });
    } catch (err: any) {
      notify("Delete Failed", "error", err?.message);
    }
  };

  const toggleCompare = (id: number) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length >= 3 ? [...prev.slice(1), id] : [...prev, id]
    );
  };

  const handleRunCompare = async () => {
    if (compareIds.length < 2) {
      notify("Select Properties", "warning", "Select 2 or 3 properties to compare side by side.");
      return;
    }
    try {
      const res = await api.compareProperties({ property_ids: compareIds });
      setCompareResult(res);
      setCompareOpen(true);
    } catch (err: any) {
      notify("Comparison Error", "error", err?.message);
    }
  };

  return (
    <div className="space-y-5">
      {/* Demo Disclaimer + Controls */}
      <Card className="p-4 space-y-3">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div className="flex flex-1 flex-wrap items-center gap-2">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="h-4 w-4 text-[#68766F] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search properties by title, code, locality..."
                aria-label="Search properties"
                className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] pl-9 pr-3 py-2 text-sm"
              />
            </div>

            <select
              aria-label="Filter by location"
              value={locationFilter}
              onChange={(e) => setLocationFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Localities</option>
              {LOCALITIES.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by configuration"
              value={configFilter}
              onChange={(e) => setConfigFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Configs</option>
              {CONFIGS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by property type"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Types</option>
              {PROPERTY_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by availability"
              value={availFilter}
              onChange={(e) => setAvailFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Statuses</option>
              {AVAILABILITY.map((a) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap gap-2">
            {compareIds.length >= 2 && (
              <Button variant="outline" onClick={() => void handleRunCompare()}>
                Compare ({compareIds.length})
              </Button>
            )}
            <Button variant="secondary" onClick={() => setMatchOpen(true)}>
              <Sparkles className="h-4 w-4" /> Match Finder
            </Button>
            <Button onClick={() => setFormOpen(true)}>
              <Plus className="h-4 w-4" /> Add Property
            </Button>
          </div>
        </div>
        <p className="text-[11px] text-[#68766F]">
          Demo Inventory Notice: Seeded Bhubaneswar listings are fictional demonstration records with explicit availability tracking.
        </p>
      </Card>

      {/* Inventory Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Skeleton key={i} className="h-64" />
          ))}
        </div>
      ) : properties.length === 0 ? (
        <EmptyState
          icon={<Building2 className="h-6 w-6" />}
          title="No properties match your filters"
          description="Try broadening your locality or configuration filters."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {properties.map((prop) => (
            <Card
              key={prop.id}
              onClick={() => {
                setDetailProp(prop);
                setGalleryIndex(0);
              }}
              className="overflow-hidden flex flex-col group cursor-pointer hover:shadow-xl hover:border-[#13856A]/50 transition-all duration-300"
            >
              {/* Cover Image Container */}
              <div className="relative h-48 w-full bg-[#192B25]/5 overflow-hidden border-b border-[#E5EAE6]">
                <img
                  src={prop.images?.[0] || getPropertyFallbackImage(prop.property_type, prop.configuration)}
                  alt={`${prop.title} preview`}
                  loading="lazy"
                  onError={(e) => {
                    e.currentTarget.src = getPropertyFallbackImage(prop.property_type, prop.configuration);
                  }}
                  className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-108"
                />
                {/* Badges on image */}
                <div className="absolute top-2.5 left-2.5 flex items-center gap-1.5 flex-wrap">
                  <span className="rounded-md bg-black/65 px-2 py-0.5 text-[10px] font-bold text-white backdrop-blur-sm shadow">
                    {prop.property_type}
                  </span>
                  <span className="rounded-md bg-black/65 px-2 py-0.5 text-[10px] font-medium text-emerald-300 backdrop-blur-sm shadow">
                    {prop.configuration}
                  </span>
                  <span className="rounded-md bg-[#13856A]/90 px-2 py-0.5 text-[10px] font-semibold text-white shadow">
                    {prop.transaction_type}
                  </span>
                </div>

                <div className="absolute bottom-2 left-2.5 right-2.5 flex items-center justify-between pointer-events-none">
                  <span className="rounded bg-black/65 px-2 py-0.5 text-[10px] text-white/95 backdrop-blur-sm">
                    Demo • Illustrative Photo
                  </span>
                  {prop.images && prop.images.length > 1 && (
                    <span className="rounded bg-black/70 px-2 py-0.5 text-[10px] font-semibold text-white backdrop-blur-sm">
                      📷 {prop.images.length} photos
                    </span>
                  )}
                </div>
              </div>

              {/* Card Body */}
              <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <span className="text-[11px] font-bold text-[#13856A] uppercase tracking-wider block">
                        {prop.property_code}
                      </span>
                      <h3 className="text-sm font-bold text-[#192B25] group-hover:text-[#13856A] transition-colors truncate">
                        {prop.title}
                      </h3>
                    </div>
                    <Badge tone={prop.availability_status === "Available" ? "success" : "danger"}>
                      {prop.availability_status}
                    </Badge>
                  </div>

                  <p className="mt-1.5 flex items-center gap-1 text-xs text-[#68766F]">
                    <MapPin className="h-3.5 w-3.5 text-[#13856A] shrink-0" />
                    <span className="truncate">{prop.location}</span>
                    <span>•</span>
                    <span>{prop.configuration}</span>
                    <span>•</span>
                    <span className="font-semibold text-[#192B25]">{prop.area_sqft} sq ft</span>
                  </p>

                  <div className="mt-2.5 flex items-baseline justify-between">
                    <p className="text-lg font-black text-[#08634F]">
                      {formatINR(prop.price)}
                      {prop.transaction_type === "Rent" ? "/mo" : ""}
                    </p>
                    {prop.area_sqft > 0 && (
                      <span className="text-[11px] font-medium text-[#68766F]">
                        ₹{Math.round(prop.price / prop.area_sqft).toLocaleString("en-IN")}/sq ft
                      </span>
                    )}
                  </div>

                  <p className="mt-1 text-xs text-[#495750] line-clamp-2 leading-relaxed">
                    {prop.description}
                  </p>
                </div>

                {/* Card Action Footer */}
                <div
                  className="flex items-center justify-between gap-2 pt-3 border-t border-[#E5EAE6]"
                  onClick={(e) => e.stopPropagation()}
                >
                  <select
                    aria-label={`Change availability for ${prop.title}`}
                    value={prop.availability_status}
                    onChange={(e) => void handleToggleStatus(prop, e.target.value)}
                    className="rounded-lg border border-[#E5EAE6] px-2 py-1 text-xs bg-white font-medium"
                  >
                    {AVAILABILITY.map((a) => (
                      <option key={a} value={a}>
                        {a}
                      </option>
                    ))}
                  </select>
                  <div className="flex items-center gap-1">
                    <Button
                      variant={compareIds.includes(prop.id) ? "secondary" : "outline"}
                      size="sm"
                      onClick={() => toggleCompare(prop.id)}
                    >
                      {compareIds.includes(prop.id) ? "Selected" : "Compare"}
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => {
                        setDetailProp(prop);
                        setGalleryIndex(0);
                      }}
                    >
                      Details
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => setDeleteTarget(prop)} title="Delete property">
                      <Trash2 className="h-4 w-4 text-[#D9534F]" />
                    </Button>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Deterministic Property Matcher Modal */}
      <Modal
        open={matchOpen}
        onClose={() => setMatchOpen(false)}
        title="Deterministic Property Matching Engine"
        subtitle="Only verified 'Available' inventory is matched; sold/unavailable units are strictly excluded"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleRunMatcher} className="grid grid-cols-1 sm:grid-cols-4 gap-2.5 mb-4">
          <select
            value={matchLoc}
            onChange={(e) => setMatchLoc(e.target.value)}
            aria-label="Match locality"
            className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
          >
            {LOCALITIES.map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
          <select
            value={matchCfg}
            onChange={(e) => setMatchCfg(e.target.value)}
            aria-label="Match configuration"
            className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
          >
            {CONFIGS.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            type="number"
            value={matchBudget}
            onChange={(e) => setMatchBudget(e.target.value)}
            placeholder="Max budget INR"
            aria-label="Max budget"
            className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
          />
          <Button type="submit">Find Matches</Button>
        </form>

        {matchResult && (
          <div className="space-y-3">
            <p className="text-xs font-medium text-[#08634F]">{matchResult.explanation}</p>
            {matchResult.exact_matches.map((m) => (
              <div key={m.property.id} className="rounded-xl border border-[#C6E6DC] bg-[#F4FAF8] p-3">
                <div className="flex justify-between">
                  <span className="font-semibold text-sm">{m.property.title}</span>
                  <Badge tone="success">{m.match_score}% Match</Badge>
                </div>
                <p className="text-xs text-[#08634F] font-bold mt-1">{formatINR(m.property.price)}</p>
                <div className="mt-1.5 flex flex-wrap gap-2 text-[11px] text-[#495750]">
                  {m.match_reasons.map((r, i) => (
                    <span key={i} className="inline-flex items-center gap-1">
                      <CheckCircle2 className="h-3 w-3 text-[#24966E]" /> {r}
                    </span>
                  ))}
                </div>
              </div>
            ))}
            {matchResult.nearby_alternatives.length > 0 && (
              <div className="pt-2 border-t border-[#E5EAE6] space-y-2">
                <p className="text-xs font-semibold text-[#9A6315]">Nearby Alternatives</p>
                {matchResult.nearby_alternatives.map((m) => (
                  <div key={m.property.id} className="rounded-xl border border-[#E5EAE6] p-2.5 text-xs">
                    <span className="font-semibold">{m.property.title}</span> — {m.property.location} ({formatINR(m.property.price)})
                    <p className="text-[#68766F]">{m.mismatch_notes.join(" • ")}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Modal>

      {/* Add Property Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title="Add Property Listing"
        subtitle="Add a new listing to local SQLite inventory"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleCreateProperty} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              placeholder="Property Title *"
              value={formState.title}
              onChange={(e) => setFormState({ ...formState, title: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
            <select
              value={formState.location}
              onChange={(e) => setFormState({ ...formState, location: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
            >
              {LOCALITIES.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
            <select
              value={formState.property_type}
              onChange={(e) => setFormState({ ...formState, property_type: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
            >
              {PROPERTY_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <select
              value={formState.configuration}
              onChange={(e) => setFormState({ ...formState, configuration: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
            >
              {CONFIGS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <input
              required
              type="number"
              placeholder="Price in INR *"
              value={formState.price}
              onChange={(e) => setFormState({ ...formState, price: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
            <input
              required
              type="number"
              placeholder="Area in sq ft *"
              value={formState.area_sqft}
              onChange={(e) => setFormState({ ...formState, area_sqft: e.target.value })}
              className="rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>
          <input
            required
            placeholder="Full Address *"
            value={formState.full_address}
            onChange={(e) => setFormState({ ...formState, full_address: e.target.value })}
            className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
          />
          <textarea
            required
            rows={2}
            placeholder="Description *"
            value={formState.description}
            onChange={(e) => setFormState({ ...formState, description: e.target.value })}
            className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
          />

          {/* Property Image Upload */}
          <div className="rounded-xl border border-[#E5EAE6] bg-[#F7F8F5] p-3 space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-[#192B25] flex items-center gap-1.5">
                <ImageIcon className="h-4 w-4 text-[#13856A]" />
                Property Photos (Upload / Attach)
              </label>
              <span className="text-[11px] text-[#68766F]">JPEG, PNG, WebP (max 5MB)</span>
            </div>
            <div className="flex items-center gap-2">
              <label className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5EAE6] bg-white px-3 py-1.5 text-xs font-medium text-[#192B25] hover:bg-[#F4FAF8] cursor-pointer shadow-sm">
                <Upload className="h-3.5 w-3.5 text-[#13856A]" />
                {uploadingImage ? "Uploading..." : "Choose Image File"}
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  disabled={uploadingImage}
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    setUploadingImage(true);
                    try {
                      const res = await api.uploadPropertyImage(file);
                      setCustomImages((prev) => [...prev, res.url]);
                      notify("Image Uploaded", "success", "Photo attached to property.");
                    } catch (err: any) {
                      notify("Upload Failed", "error", err?.message);
                    } finally {
                      setUploadingImage(false);
                    }
                  }}
                />
              </label>
              <span className="text-[11px] text-[#68766F]">
                {customImages.length === 0
                  ? "Optional: If none uploaded, curated architectural sample photos will be assigned automatically."
                  : `${customImages.length} photo(s) selected`}
              </span>
            </div>
            {customImages.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {customImages.map((imgUrl, idx) => (
                  <div key={idx} className="relative h-14 w-14 rounded-lg overflow-hidden border border-[#E5EAE6]">
                    <img src={imgUrl} alt="Uploaded" className="h-full w-full object-cover" />
                    <button
                      type="button"
                      onClick={() => setCustomImages((prev) => prev.filter((_, i) => i !== idx))}
                      className="absolute top-0 right-0 bg-black/75 text-white rounded-bl p-0.5 text-[10px]"
                      title="Remove"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Property</Button>
          </div>
        </form>
      </Modal>

      {/* Detail Modal */}
      <PropertyDetailModal
        property={detailProp}
        onClose={() => setDetailProp(null)}
        onToggleStatus={handleToggleStatus}
      />

      <Modal
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        title="Side-by-Side Property Comparison"
        subtitle={compareResult?.summary || ""}
        maxWidth="max-w-3xl"
      >
        {compareResult && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#FAFBF9] border-b border-[#E5EAE6]">
                <tr>
                  <th className="px-3 py-2 text-[#68766F]">Attribute</th>
                  {compareResult.compared_properties.map((item: any) => (
                    <th key={item.property.id} className="px-3 py-2 font-bold text-[#192B25]">
                      {item.property.title} ({item.property.property_code})
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAE6]">
                {[
                  { label: "Locality", get: (it: any) => it.property.location },
                  { label: "Configuration", get: (it: any) => `${it.property.configuration} (${it.property.property_type})` },
                  { label: "Price", get: (it: any) => formatINR(it.property.price) },
                  { label: "Rate / sq ft", get: (it: any) => `₹${Number(it.price_per_sqft).toLocaleString("en-IN")}/sq ft` },
                  { label: "Super Built-up Area", get: (it: any) => `${it.property.area_sqft} sq ft` },
                  { label: "Carpet Area", get: (it: any) => (it.property.carpet_area_sqft ? `${it.property.carpet_area_sqft} sq ft` : "N/A") },
                  { label: "Furnishing / Facing", get: (it: any) => `${it.property.furnishing} • ${it.property.facing || "East"}` },
                  { label: "Parking", get: (it: any) => it.property.parking },
                  { label: "Amenities", get: (it: any) => `${it.amenity_count} (${(it.property.amenities || []).slice(0, 3).join(", ")})` },
                  { label: "Status", get: (it: any) => it.property.availability_status },
                ].map((row) => (
                  <tr key={row.label}>
                    <td className="px-3 py-2 font-semibold text-[#68766F]">{row.label}</td>
                    {compareResult.compared_properties.map((item: any) => (
                      <td key={item.property.id} className="px-3 py-2 text-[#192B25]">
                        {row.get(item)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        title="Delete Property"
        message={`Delete ${deleteTarget?.title} (${deleteTarget?.property_code}) from inventory?`}
        confirmLabel="Delete Property"
        danger
      />
    </div>
  );
}
